#!/usr/bin/env python3
"""명세의 요구사항이 테스트에 하나씩 연결돼 있는지 확인한다.

CatchCatch에서는 1,458줄 명세가 판매처별 평균(§8.6), 같은 offer만 보는 시점 판단(§14.7),
샘플 이력 사용(§3.1)을 정확히 요구했지만, 테스트는 단위 경계값만 봤고 코드는 그 요구를 어겼다.
명세는 검사로 바뀌어야 지켜진다.

규칙: 명세에서 지켜야 할 문장마다 ID를 단다 (기본 형식 `REQ-PRICE-AVG` 처럼 REQ-로 시작).
그 요구를 검사하는 테스트의 이름이나 주석에 같은 ID를 적는다.

설정 (docs/project/guard.json 의 "spec_trace"): spec_globs, test_globs, id_pattern
사용법:
  python3 spec_trace.py [저장소]
  python3 spec_trace.py [저장소] --spec docs/spec.md --pattern '§\\d+(\\.\\d+)*'
종료 코드: 0 모든 요구사항에 테스트 있음, 1 빠진 요구사항 있음, 2 명세에서 ID를 하나도 못 찾음.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_config, repo_root, walk_files  # noqa: E402


def collect(paths: list[Path], pattern: re.Pattern, root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            for match in pattern.finditer(line):
                found.setdefault(match.group(0), f"{path.relative_to(root).as_posix()}:{number}  {line.strip()[:70]}")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--spec", action="append", help="명세 파일 또는 glob (여러 번)")
    parser.add_argument("--tests", action="append", help="테스트 glob (여러 번)")
    parser.add_argument("--pattern", help="요구사항 ID 정규식")
    parser.add_argument("--limit", type=int, default=30, help="빠진 요구사항을 몇 개까지 보여 줄지")
    args = parser.parse_args()
    root = repo_root(args.repo) or Path(args.repo).resolve()
    cfg = load_config(root)["spec_trace"]
    pattern = re.compile(args.pattern or cfg["id_pattern"])
    spec_files = walk_files(root, args.spec or cfg["spec_globs"])
    test_files = walk_files(root, args.tests or cfg["test_globs"])
    test_set = set(test_files)
    spec_files = [p for p in spec_files if p not in test_set]
    required = collect(spec_files, pattern, root)
    tested = collect(test_files, pattern, root)
    if not required:
        print(f"명세 {len(spec_files)}개 파일에서 요구사항 ID({pattern.pattern})를 찾지 못했습니다.")
        print("지켜야 할 문장마다 ID를 달아야 이 검사가 의미가 있습니다.")
        return 2
    missing = [rid for rid in required if rid not in tested]
    unknown = [rid for rid in tested if rid not in required]
    covered = len(required) - len(missing)
    print(f"요구사항 {len(required)}개 중 테스트에 연결된 것 {covered}개, 빠진 것 {len(missing)}개 (테스트 파일 {len(test_files)}개)")
    for rid in missing[: args.limit]:
        print(f"  ✗ {rid}  {required[rid]}")
    if len(missing) > args.limit:
        print(f"  … 외 {len(missing) - args.limit}개")
    if unknown:
        print(f"명세에 없는 ID를 가리키는 테스트 {len(unknown)}개:")
        for rid in unknown[:10]:
            print(f"  ? {rid}  {tested[rid]}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
