#!/usr/bin/env python3
"""공유 계약 패키지를 모든 소비처가 실제로 쓰는지 확인한다 (JS/TS 저장소).

Drivacy에서는 `packages/shared` Zod 계약이 있었지만 web과 mobile이 그 패키지에 의존하지 않았고,
보험사 웹은 실제 API 없이 화면을 그렸다. 계약은 있어도 강제되지 않으면 없는 것과 같다.

설정 (docs/project/guard.json):
  "contracts": [
    {"package": "@drivacy/shared", "consumers": ["apps/backend", "apps/web", "apps/mobile"]}
  ]
설정이 없으면 --package 와 --consumer 로 준다.

검사:
  1. 소비처 package.json 의 dependencies/devDependencies/peerDependencies 에 계약 패키지가 있는가
  2. 소비처 소스(.ts .tsx .js .jsx .mjs)에 그 패키지를 import 하는 줄이 하나라도 있는가 (테스트 파일 제외)
종료 코드: 0 모두 통과, 1 빠진 곳 있음, 2 입력 오류.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SKIP_DIRS, load_config, repo_root  # noqa: E402

SOURCE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
TEST_NAME = re.compile(r"(\.test\.|\.spec\.|__tests__|/tests?/)")


def declared(consumer: Path, package: str) -> bool:
    manifest = consumer / "package.json"
    if not manifest.is_file():
        return False
    data = json.loads(manifest.read_text(encoding="utf-8"))
    return any(package in (data.get(key) or {}) for key in ("dependencies", "devDependencies", "peerDependencies"))


def imports(consumer: Path, package: str) -> list[str]:
    pattern = re.compile(r"""(from\s+|require\(\s*|import\(\s*|import\s+)['"]""" + re.escape(package) + r"""(['"/])""")
    hits: list[str] = []
    for path in consumer.rglob("*"):
        if path.suffix not in SOURCE_EXT or not path.is_file():
            continue
        rel = path.relative_to(consumer)
        if any(part in SKIP_DIRS for part in rel.parts) or TEST_NAME.search("/" + rel.as_posix()):
            continue
        try:
            if pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
                hits.append(rel.as_posix())
        except OSError:
            continue
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--package")
    parser.add_argument("--consumer", action="append")
    args = parser.parse_args()
    root = repo_root(args.repo) or Path(args.repo).resolve()
    contracts = load_config(root)["contracts"]
    if args.package:
        contracts = [{"package": args.package, "consumers": args.consumer or []}]
    if not contracts:
        print("확인할 계약이 없습니다. guard.json 의 contracts 나 --package/--consumer 를 주세요.", file=sys.stderr)
        return 2
    failed = False
    for contract in contracts:
        package = contract["package"]
        print(f"계약 {package}")
        for name in contract["consumers"]:
            consumer = root / name
            if not consumer.is_dir():
                print(f"  ✗ {name}: 폴더가 없습니다")
                failed = True
                continue
            dep = declared(consumer, package)
            used = imports(consumer, package)
            ok = dep and bool(used)
            failed |= not ok
            mark = "✓" if ok else "✗"
            detail = f"의존성 {'있음' if dep else '없음'}, import {len(used)}개 파일"
            print(f"  {mark} {name}: {detail}" + (f" (예: {used[0]})" if used else ""))
    if failed:
        print("\n빠진 소비처는 계약 패키지에 의존하고 그 타입·스키마로 요청과 응답을 검사하게 바꾸세요.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
