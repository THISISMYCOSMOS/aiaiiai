#!/usr/bin/env python3
"""PreToolUse(Bash) 훅: 너무 큰 커밋을 막고 나누게 한다.

CatchCatch의 통합 커밋(b9aae3d, 잠금 파일 제외 24,182줄)처럼 리뷰할 수 없는 크기의 커밋을 막는다.
잠금 파일과 생성 파일(guard.json의 commit_ignore)은 세지 않는다.

- `git commit`이 아닌 명령은 그냥 통과한다.
- 스테이지된 변경(`-a`면 추적 중인 변경 전체)의 추가+삭제 줄이 commit_max_lines를 넘으면
  deny로 돌려보내며, 큰 파일 순서로 나눌 단서를 준다.
- 사용자가 큰 커밋을 승인했다면 명령 앞에 `PROJECT_GUARD_ALLOW_BIG_COMMIT=1`을 붙여 다시 실행한다.

단독 실행: python3 commit_size_gate.py --check [저장소 경로]
"""

from __future__ import annotations

import fnmatch
import json
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import git, load_config, repo_root  # noqa: E402

BYPASS = "PROJECT_GUARD_ALLOW_BIG_COMMIT=1"


def find_commit(command: str, cwd: str) -> tuple[str, bool] | None:
    """명령 안의 git commit을 찾아 (저장소 경로, -a 여부)를 돌려준다."""
    workdir = cwd
    for segment in re.split(r"&&|\|\||;|\n", command):
        try:
            words = shlex.split(segment)
        except ValueError:
            words = segment.split()
        while words and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[0]):
            words = words[1:]
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            target = Path(words[1]).expanduser()
            workdir = str(target if target.is_absolute() else Path(workdir) / target)
            continue
        if words[0] != "git":
            continue
        rest = words[1:]
        repo = workdir
        while rest and rest[0].startswith("-"):
            if rest[0] == "-C" and len(rest) > 1:
                target = Path(rest[1]).expanduser()
                repo = str(target if target.is_absolute() else Path(workdir) / target)
                rest = rest[2:]
            elif rest[0] == "-c" and len(rest) > 1:
                rest = rest[2:]
            else:
                rest = rest[1:]
        if rest and rest[0] == "commit":
            flags = rest[1:]
            all_flag = any(
                f in ("-a", "--all") or (re.fullmatch(r"-[A-Za-z]+", f) is not None and "a" in f[1:])
                for f in flags
                if not f.startswith("--") or f == "--all"
            )
            return repo, all_flag
    return None


def measure(repo: str, all_flag: bool, ignore: list[str]) -> tuple[int, list[tuple[int, str]], int]:
    args = ["diff", "--numstat", "HEAD"] if all_flag else ["diff", "--cached", "--numstat"]
    raw = git(args, repo)
    if not raw and all_flag:
        raw = git(["diff", "--cached", "--numstat"], repo)
    total = 0
    skipped = 0
    files: list[tuple[int, str]] = []
    for line in raw.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added, deleted, name = parts[0], parts[1], parts[2]
        base = name.rsplit("/", 1)[-1]
        if added == "-" or any(fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(base, pat) for pat in ignore):
            skipped += 1
            continue
        lines = int(added) + int(deleted)
        total += lines
        files.append((lines, name))
    files.sort(reverse=True)
    return total, files, skipped


def reason_text(total: int, limit: int, files: list[tuple[int, str]], skipped: int) -> str:
    top = "\n".join(f"  {n:>6}줄  {name}" for n, name in files[:8])
    return (
        f"커밋이 너무 큽니다: 생성·잠금 파일 {skipped}개를 빼고 {total}줄 (한도 {limit}줄).\n"
        "리뷰할 수 없는 크기의 커밋은 명세 위반과 버그를 숨깁니다(CatchCatch 통합 커밋 b9aae3d는 잠금 파일을 빼고도 24,182줄이었습니다).\n"
        "기능이나 계층 단위로 나눠 `git reset`/`git add -p`로 다시 스테이지하세요. 큰 파일:\n"
        f"{top}\n"
        f"사용자가 이 크기를 승인했다면 명령 앞에 {BYPASS} 를 붙여 다시 실행하세요."
    )


def hook() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if "commit" not in command or BYPASS in command:
        return 0
    found = find_commit(command, data.get("cwd") or ".")
    if not found:
        return 0
    repo, all_flag = found
    root = repo_root(repo)
    if root is None:
        return 0
    config = load_config(root)
    limit = int(config["commit_max_lines"])
    total, files, skipped = measure(str(root), all_flag, config["commit_ignore"])
    if total <= limit:
        return 0
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason_text(total, limit, files, skipped),
        }
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


def check(path: str) -> int:
    root = repo_root(path)
    if root is None:
        print("git 저장소가 아닙니다.", file=sys.stderr)
        return 2
    config = load_config(root)
    limit = int(config["commit_max_lines"])
    total, files, skipped = measure(str(root), False, config["commit_ignore"])
    if total > limit:
        print(reason_text(total, limit, files, skipped))
        return 1
    print(f"스테이지된 변경 {total}줄 (한도 {limit}줄, 제외 {skipped}개). 통과.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(check(sys.argv[2] if len(sys.argv) > 2 else "."))
    sys.exit(hook())
