#!/usr/bin/env python3
"""SessionStart / Stop 훅: 프로젝트 상태 파일을 읽어 지금 해야 할 일을 기억 대신 보여 준다.

2026 회고에서 확인한 것: project 스킬에 규칙이 다 적혀 있어도 스스로 켜지지 않았고,
중심 파일인 docs/project/STATUS.md 는 6개 저장소 어디에도 없었다. 사람 시험은 일정에 적고도 0건이었다.

SessionStart (기본): STATUS.md 가 있으면 지금 단계, 못 채운 조건, 마감까지 남은 날,
  빈 사람 확인 칸, 비어 있는 데모 장면 카드, 마감 직전 커밋 쏠림을 Claude 컨텍스트에 넣는다.
  STATUS.md 가 없고 최근 14일 커밋이 10개 이상이면 만들자고 한 줄만 말한다. 그 밖에는 조용하다.
--stop: 기한이 지난 사람 확인 칸이 비어 있으면 사용자에게 한 줄 알린다(20시간에 한 번).
--print [경로]: 훅 없이 같은 요약을 출력한다.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import git, load_config, repo_root  # noqa: E402

STATUS_REL = Path("docs/project/STATUS.md")
DONE = ("예", "yes", "건너뜀", "해당 없음", "통과", "완료")
NOT_PEOPLE_EXACT = ("본인", "나", "저", "me", "self")
NOT_PEOPLE_PART = ("claude", "모델", "에이전트", "agent", "gpt", "codex", "fable", "sonnet", "opus", "haiku", "llm")


def not_a_person(who: str) -> bool:
    name = who.strip().lower()
    return not name or name in NOT_PEOPLE_EXACT or any(part in name for part in NOT_PEOPLE_PART)
DEMO_FIELDS = ("누가", "잃는 것", "장면", "위기 순간", "쓰기 전과 후", "범위 한 줄")


def sections(text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"": []}
    current = ""
    for line in text.splitlines():
        m = re.match(r"^##\s+(.*)", line)
        if m:
            current = m.group(1).strip()
            out[current] = []
        else:
            out.setdefault(current, []).append(line)
    return out


def find_section(secs: dict[str, list[str]], name: str) -> list[str] | None:
    for key, lines in secs.items():
        if name in key:
            return lines
    return None


def table_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


def field(text: str, name: str) -> str:
    m = re.search(rf"^{re.escape(name)}[ \t]*[:：][ \t]*(.*)$", text, re.M)
    return m.group(1).strip() if m else ""


def parse_date(value: str) -> dt.datetime | None:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2}))?", value)
    if not m:
        return None
    y, mo, d, h, mi = m.groups()
    return dt.datetime(int(y), int(mo), int(d), int(h or 23), int(mi or 59))


def human_checks(secs: dict[str, list[str]], now: dt.datetime) -> tuple[list[str], list[str]]:
    """(비어 있는 항목, 기한이 지났는데 비어 있는 항목)"""
    lines = find_section(secs, "사람 확인")
    if lines is None:
        return ["'## 사람 확인' 절이 없습니다"], []
    empty, overdue = [], []
    for row in table_rows(lines):
        row += [""] * (5 - len(row))
        item, due, who, when, quote = row[:5]
        if quote.startswith("건너뜀"):
            continue
        bad_who = not_a_person(who)
        if bad_who or not when or not quote:
            label = item or "(이름 없는 항목)"
            empty.append(label + (" — 사람이 아닌 이름은 인정하지 않음" if who and bad_who else ""))
            due_at = parse_date(due)
            if due_at and due_at < now:
                overdue.append(f"{label} (기한 {due})")
    return empty, overdue


def demo_card(secs: dict[str, list[str]]) -> list[str]:
    lines = find_section(secs, "데모 장면")
    if lines is None:
        return list(DEMO_FIELDS)
    text = "\n".join(lines)
    return [name for name in DEMO_FIELDS if not field(text, name)]


def crunch(root: Path, deadline: dt.datetime | None, now: dt.datetime) -> str:
    if deadline is None:
        return ""
    stamps = [int(s) for s in git(["log", "--no-merges", "--format=%ct", "--since=60 days ago"], root).split()]
    if len(stamps) < 10:
        return ""
    cutoff = deadline.timestamp() - 48 * 3600
    late = sum(1 for s in stamps if cutoff <= s <= deadline.timestamp())
    before = sum(1 for s in stamps if s <= deadline.timestamp())
    if now < deadline - dt.timedelta(hours=48) or before == 0:
        return ""
    share = late / before
    if share >= 0.4:
        return f"마감 전 48시간에 커밋 {before}개 중 {late}개({share:.0%})가 몰렸습니다. 기능을 빼고 증거와 발표를 지키세요."
    return ""


def brief(root: Path, now: dt.datetime) -> tuple[str, str] | None:
    path = root / STATUS_REL
    if not path.is_file():
        if not load_config(root).get("status_nudge", True):
            return None
        recent = git(["rev-list", "--count", "--since=14 days ago", "HEAD"], root).strip()
        if recent.isdigit() and int(recent) >= 10:
            msg = (
                f"이 저장소는 최근 14일 커밋이 {recent}개인데 {STATUS_REL} 가 없습니다. "
                "새 기능·외부 공개·발표가 걸린 작업이면 project-guard:start 로 상태 파일을 만들자고 사용자에게 한 번 제안하세요."
            )
            return msg, ""
        return None
    text = path.read_text(encoding="utf-8")
    secs = sections(text)
    stage_lines = [l.strip() for l in (find_section(secs, "지금 단계") or []) if l.strip()]
    stage = stage_lines[0] if stage_lines else "적혀 있지 않음"
    stage_no = int(m.group(0)) if (m := re.match(r"\d+", stage)) else 0
    unmet = []
    for row in table_rows(find_section(secs, "넘어가는 조건") or []):
        if len(row) < 2 or not row[0] or any(word in row[1].lower() for word in DONE):
            continue
        row_no = re.match(r"\d+", row[0])
        if row_no and int(row_no.group(0)) > stage_no:
            continue
        unmet.append(row[0])
    header = "\n".join(secs[""])
    deadline = parse_date(field(header, "마감"))
    updated = parse_date(field(header, "마지막 갱신"))
    empty, overdue = human_checks(secs, now)
    demo_missing = demo_card(secs)
    lines = [f"[project-guard] {STATUS_REL}: 지금 단계 {stage}"]
    if deadline:
        left = deadline - now
        lines.append(f"- 마감 {deadline:%Y-%m-%d %H:%M}, 남은 시간 {left.days}일 {left.seconds // 3600}시간")
    if updated and (now - updated).days >= 3:
        lines.append(f"- 상태 파일을 {(now - updated).days}일 동안 갱신하지 않았습니다. 지금 단계와 조건을 먼저 고치세요.")
    if unmet:
        lines.append(f"- 못 채운 조건: {', '.join(unmet[:9])}")
    if empty:
        lines.append(f"- 사람 확인 빈칸 {len(empty)}개: {'; '.join(empty[:6])}")
    if overdue:
        lines.append(f"- 기한 지난 사람 확인: {'; '.join(overdue[:6])}. 다른 일보다 먼저 사용자에게 누구에게 언제 할지 물으세요.")
    if stage_no >= 2 and demo_missing:
        lines.append(f"- 데모 장면 카드 빈칸: {', '.join(demo_missing)}. 2단계(포지셔닝)에서 채워야 합니다.")
    if warn := crunch(root, deadline, now):
        lines.append(f"- {warn}")
    lines.append("판단이 필요한 칸은 Claude가 채우지 않습니다. 사람 이름·날짜·받아 적은 말은 사용자에게 받아 적으세요.")
    short = f"project-guard: 단계 {stage}" + (f", 사람 확인 기한 지남 {len(overdue)}개" if overdue else "") + (
        f", 마감까지 {(deadline - now).days}일" if deadline else ""
    )
    return "\n".join(lines), short


def session_start() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        data = {}
    root = repo_root(data.get("cwd") or ".")
    if root is None:
        return 0
    result = brief(root, dt.datetime.now())
    if not result:
        return 0
    context, short = result
    out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}
    if short:
        out["systemMessage"] = short
    print(json.dumps(out, ensure_ascii=False))
    return 0


def stop() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        data = {}
    root = repo_root(data.get("cwd") or ".")
    if root is None or not (root / STATUS_REL).is_file():
        return 0
    stamp_dir = Path(git(["rev-parse", "--git-dir"], root).strip() or ".git")
    if not stamp_dir.is_absolute():
        stamp_dir = root / stamp_dir
    stamp = stamp_dir / "project-guard-stop-stamp"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < 20 * 3600:
        return 0
    secs = sections((root / STATUS_REL).read_text(encoding="utf-8"))
    _, overdue = human_checks(secs, dt.datetime.now())
    if not overdue:
        return 0
    stamp.touch()
    msg = f"project-guard: 기한이 지난 사람 확인 {len(overdue)}개 — {'; '.join(overdue[:3])}. 누구에게 언제 할지 정해 STATUS.md에 적어 주세요."
    print(json.dumps({"systemMessage": msg}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--stop":
        sys.exit(stop())
    if len(sys.argv) > 1 and sys.argv[1] == "--print":
        root = repo_root(sys.argv[2] if len(sys.argv) > 2 else ".")
        result = brief(root, dt.datetime.now()) if root else None
        print(result[0] if result else "보여 줄 것이 없습니다(STATUS.md 없음, 최근 커밋 적음).")
        sys.exit(0)
    sys.exit(session_start())
