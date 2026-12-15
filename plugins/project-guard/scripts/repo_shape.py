#!/usr/bin/env python3
"""저장소의 작업 모양을 숫자로 본다: 회고와 진행 중 점검에 쓴다.

2026 회고에서 여섯 프로젝트 모두 마감 직전에 일이 몰렸다(MGG 마지막 날 21/65, InvoiceX 마지막 이틀 44/176,
CatchCatch 마지막 날 56,476줄 단일 커밋, HSK 내 커밋 49개 중 47개가 마감 전 22시간).
이 스크립트는 그 숫자를 매번 같은 방식으로 낸다.

사용법:
  python3 repo_shape.py [저장소] [--deadline "2026-12-03 13:00"] [--author 이름] [--hours 48]
출력: 커밋 수(merge 제외), 커밋당 평균 추가 줄, 가장 큰 커밋(잠금·생성 파일 포함/제외),
      작성자별 커밋·추가 줄, 날짜별 커밋 상위, 마감 전 N시간에 몰린 비율.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import git, load_config, repo_root  # noqa: E402


def ignored(name: str, patterns: list[str]) -> bool:
    base = name.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(name, p) or fnmatch.fnmatch(base, p) for p in patterns)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--deadline", help="YYYY-MM-DD HH:MM (저장소 커밋 시각과 같은 시간대)")
    parser.add_argument("--author", help="이 이름이 들어간 작성자만 마감 쏠림에 센다")
    parser.add_argument("--hours", type=int, default=48)
    args = parser.parse_args()
    root = repo_root(args.repo)
    if root is None:
        print("git 저장소가 아닙니다.", file=sys.stderr)
        return 2
    patterns = load_config(root)["commit_ignore"]
    raw = git(["log", "--no-merges", "--numstat", "--format=@%h|%an|%ct|%ad", "--date=short"], root)
    commits = []
    current = None
    for line in raw.splitlines():
        if line.startswith("@"):
            h, author, ts, day = line[1:].split("|", 3)
            current = {"hash": h, "author": author, "ts": int(ts), "day": day, "all": 0, "real": 0}
            commits.append(current)
        elif current and line.count("\t") >= 2:
            added, _deleted, name = line.split("\t", 2)
            if added == "-":
                continue
            current["all"] += int(added)
            if not ignored(name, patterns):
                current["real"] += int(added)
    if not commits:
        print("커밋이 없습니다.")
        return 0
    total = len(commits)
    biggest = max(commits, key=lambda c: c["all"])
    biggest_real = max(commits, key=lambda c: c["real"])
    print(f"커밋 {total}개 (merge 제외), 커밋당 평균 추가 {sum(c['all'] for c in commits) / total:,.0f}줄 "
          f"(잠금·생성 파일 제외 {sum(c['real'] for c in commits) / total:,.0f}줄)")
    print(f"가장 큰 커밋: {biggest['hash']} {biggest['all']:,}줄 ({biggest['day']}, {biggest['author']}); "
          f"잠금·생성 제외 최대 {biggest_real['hash']} {biggest_real['real']:,}줄")
    by_author = defaultdict(lambda: [0, 0])
    for c in commits:
        by_author[c["author"]][0] += 1
        by_author[c["author"]][1] += c["real"]
    print("작성자별 (커밋, 잠금·생성 제외 추가 줄):")
    for author, (n, lines) in sorted(by_author.items(), key=lambda kv: -kv[1][0]):
        print(f"  {author}: {n}, {lines:,}")
    days = Counter(c["day"] for c in commits)
    print("커밋이 많은 날:", ", ".join(f"{d} {n}개" for d, n in days.most_common(5)))
    if args.deadline:
        deadline = dt.datetime.strptime(args.deadline, "%Y-%m-%d %H:%M").timestamp()
        pool = [c for c in commits if not args.author or args.author in c["author"]]
        before = [c for c in pool if c["ts"] <= deadline]
        late = [c for c in before if c["ts"] >= deadline - args.hours * 3600]
        if before:
            print(f"마감 전 {args.hours}시간: 커밋 {len(before)}개 중 {len(late)}개 ({len(late) / len(before):.0%})"
                  + (f", 작성자 '{args.author}'" if args.author else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
