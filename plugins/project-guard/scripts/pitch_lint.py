#!/usr/bin/env python3
"""발표 대본 점검: 귀로 듣는 사람 기준으로 시간을 재고, 임팩트를 깎는 패턴을 센다.

HSK 본선 대본에서 실제로 있었던 문제를 결정적으로 잡는다.
- 주인공(예: 에이전트)이 늦게 나온다 (HSK: 3분 44초)
- 한 사람(사용자)이 첫 30초에 나오지 않는다
- 범위·한계 단서가 무대 위에 흩어진다 (HSK 5분 대본: 9번쯤)
- 체감되지 않는 숫자가 무대에 오른다 (HSK: +120 μUSDT)

시간은 한글 음절 수 ÷ 초당 음절(기본 4.5)로 계산한다. 영어 단어는 모음 묶음, 숫자는 자릿수로 센다.
대략값이므로 실제로 소리 내 읽어 확인한다.

사용법:
  python3 pitch_lint.py 대본.md
  python3 pitch_lint.py pitch-prep.md --section "5분 시나리오" --column "말할 문장"
  python3 pitch_lint.py 대본.md --hero 에이전트 --json
종료 코드: 0 통과, 1 기준 위반, 2 입력 오류.
설정: 저장소 docs/project/guard.json 의 "pitch" 항목(_common.py DEFAULTS 참고).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_config, repo_root  # noqa: E402

HANGUL = re.compile(r"[가-힣]")
LATIN_WORD = re.compile(r"[A-Za-z]+")
DIGIT = re.compile(r"\d")
TINY = re.compile(r"(μ|마이크로|\b0\.0\d+|[+−-]?0\.\d+\s*%)")


def syllables(text: str) -> int:
    count = len(HANGUL.findall(text))
    for word in LATIN_WORD.findall(text):
        count += max(1, len(re.findall(r"[aeiouyAEIOUY]+", word)))
    count += len(DIGIT.findall(text))
    return count


def clean(text: str) -> str:
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`>#|]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", body)]


def spoken_lines(text: str, section: str | None, column: str | None) -> list[str]:
    lines = text.splitlines()
    if section:
        start = None
        level = 0
        for i, line in enumerate(lines):
            m = re.match(r"^(#+)\s+(.*)", line)
            if m and section in m.group(2):
                start, level = i + 1, len(m.group(1))
                break
        if start is None:
            raise ValueError(f"제목에 '{section}'이 들어간 절을 찾지 못했습니다.")
        end = len(lines)
        for j in range(start, len(lines)):
            m = re.match(r"^(#+)\s+", lines[j])
            if m and len(m.group(1)) <= level:
                end = j
                break
        lines = lines[start:end]
    out: list[str] = []
    if column:
        index = None
        for line in lines:
            if not line.strip().startswith("|"):
                index = None
                continue
            cells = split_row(line)
            if index is None:
                if column in cells:
                    index = cells.index(column)
                continue
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            if index < len(cells) and cells[index]:
                out.append(clean(cells[index]))
        if not out:
            raise ValueError(f"'{column}' 열이 있는 표를 찾지 못했습니다.")
        return out
    for line in lines:
        if not line.strip() or re.match(r"^\s*(#|\|?\s*:?-{3})", line):
            continue
        out.append(clean(line))
    return [line for line in out if line]


def fmt(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def first_hit(timeline: list[tuple[float, str]], words: list[str]) -> tuple[float, str] | None:
    for start, line in timeline:
        low = line.lower()
        for word in words:
            if word.lower() in low:
                return start, word
    return None


def analyse(lines: list[str], cfg: dict, hero: list[str]) -> dict:
    rate = float(cfg["syllables_per_second"])
    timeline: list[tuple[float, str]] = []
    clock = 0.0
    for line in lines:
        timeline.append((clock, line))
        clock += syllables(line) / rate
    total = clock
    hedges = []
    for start, line in timeline:
        words = [word for word in cfg["hedges"] if word in line]
        if words:
            hedges.append({"at": fmt(start), "words": words, "line": line[:80]})
    tiny = [
        {"at": fmt(start), "match": m.group(0), "line": line[:80]}
        for start, line in timeline
        for m in TINY.finditer(line)
    ]
    hero_hit = first_hit(timeline, hero)
    person_hit = first_hit(timeline, cfg["person"])
    allowed = max(1, round(cfg["max_hedges_per_5min"] * max(total, 60) / 300))
    problems = []
    if hero and (hero_hit is None or hero_hit[0] > cfg["hero_deadline_seconds"]):
        when = fmt(hero_hit[0]) if hero_hit else "끝까지 안 나옴"
        problems.append(f"주인공({', '.join(hero)})이 {when}에 처음 나옵니다. {cfg['hero_deadline_seconds']}초 안에 무언가 하는 모습으로 나와야 합니다.")
    if person_hit is None or person_hit[0] > cfg["person_deadline_seconds"]:
        when = fmt(person_hit[0]) if person_hit else "끝까지 안 나옴"
        problems.append(f"한 사람(사용자)이 {when}에 처음 나옵니다. 첫 {cfg['person_deadline_seconds']}초에 누가 무엇을 잃는지 나와야 합니다.")
    if len(hedges) > allowed:
        problems.append(f"범위·한계 단서가 든 문장이 {len(hedges)}개입니다(허용 {allowed}개). 표지 한 줄과 질문 답변으로 보내세요.")
    if tiny:
        problems.append(f"체감되지 않는 숫자가 {len(tiny)}번 무대에 오릅니다. 사람이 느끼는 단위(원, 시간, 위험)로 바꾸거나 뒤로 보내세요.")
    return {
        "lines": len(lines),
        "estimated_total": fmt(total),
        "estimated_seconds": round(total, 1),
        "first_hero": {"at": fmt(hero_hit[0]), "word": hero_hit[1]} if hero_hit else None,
        "first_person": {"at": fmt(person_hit[0]), "word": person_hit[1]} if person_hit else None,
        "hedges": hedges,
        "tiny_numbers": tiny,
        "problems": problems,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--section", help="이 글자가 제목에 들어간 절만 읽는다")
    parser.add_argument("--column", help="표에서 이 이름의 열만 읽는다 (예: 말할 문장)")
    parser.add_argument("--hero", action="append", help="트랙의 주인공 단어 (여러 번 줄 수 있음)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    path = Path(args.file)
    try:
        text = path.read_text(encoding="utf-8")
        cfg = load_config(repo_root(path.resolve().parent))["pitch"]
        lines = spoken_lines(text, args.section, args.column)
    except (OSError, ValueError) as err:
        print(f"입력 오류: {err}", file=sys.stderr)
        return 2
    report = analyse(lines, cfg, args.hero or cfg["hero"])
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"대본 {report['lines']}줄, 예상 {report['estimated_total']} (초당 {cfg['syllables_per_second']}음절)")
        fh, fp = report["first_hero"], report["first_person"]
        print(f"주인공 첫 등장: {fh['at'] + ' (' + fh['word'] + ')' if fh else '없음'}")
        print(f"한 사람 첫 등장: {fp['at'] + ' (' + fp['word'] + ')' if fp else '없음'}")
        print(f"범위·한계 단서가 든 문장 {len(report['hedges'])}개:")
        for h in report["hedges"]:
            print(f"  {h['at']}  [{', '.join(h['words'])}]  {h['line']}")
        if report["tiny_numbers"]:
            print(f"체감 안 되는 숫자 {len(report['tiny_numbers'])}번:")
            for t in report["tiny_numbers"]:
                print(f"  {t['at']}  [{t['match']}]  {t['line']}")
        print()
        if report["problems"]:
            print("고칠 것:")
            for p in report["problems"]:
                print(f"- {p}")
        else:
            print("통과.")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
