"""project-guard 스크립트 테스트. 실행: python3 -m unittest discover -s plugins/project-guard/tests"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import session_brief  # noqa: E402


def run(args: list[str], cwd: Path, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True)


def make_repo(tmp: Path) -> Path:
    run(["git", "init", "-q"], tmp)
    run(["git", "config", "user.email", "t@example.com"], tmp)
    run(["git", "config", "user.name", "t"], tmp)
    (tmp / "README.md").write_text("x\n")
    run(["git", "add", "."], tmp)
    run(["git", "commit", "-qm", "init"], tmp)
    return tmp


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


class CommitGate(unittest.TestCase):
    def hook(self, repo: Path, command: str) -> dict | None:
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo)})
        out = run([sys.executable, str(SCRIPTS / "commit_size_gate.py")], repo, payload).stdout.strip()
        return json.loads(out) if out else None

    def test_big_commit_denied_lockfile_ignored_bypass_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            repo = make_repo(Path(d))
            (repo / "big.ts").write_text("x\n" * 1600)
            (repo / "sub").mkdir()
            (repo / "sub" / "package-lock.json").write_text("y\n" * 50000)
            run(["git", "add", "."], repo)
            denied = self.hook(repo, "git commit -m big")
            self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
            reason = denied["hookSpecificOutput"]["permissionDecisionReason"]
            self.assertIn("1600줄", reason)
            self.assertNotIn("package-lock", reason)
            self.assertIsNone(self.hook(repo, "PROJECT_GUARD_ALLOW_BIG_COMMIT=1 git commit -m big"))
            self.assertIsNone(self.hook(repo, "git status"))
            self.assertIsNotNone(self.hook(Path("/"), f"git -C {repo} commit -m big"))

    def test_small_commit_passes(self):
        with tempfile.TemporaryDirectory() as d:
            repo = make_repo(Path(d))
            (repo / "a.ts").write_text("x\n" * 10)
            run(["git", "add", "."], repo)
            self.assertIsNone(self.hook(repo, "cd . && git commit -m small"))


class PitchLint(unittest.TestCase):
    def test_flags_late_hero_hedges_and_tiny_numbers(self):
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "pitch.md"
            write(
                script,
                """\
                # 대본
                계산은 오프체인에서 검증은 온체인에서 하는 최적화 철학을 먼저 말씀드리겠습니다 이 구조가 왜 중요한지 길게 설명합니다 이러한 접근에서 저희는 여러 가지를 고민했습니다
                계산은 오프체인에서 검증은 온체인에서 하는 최적화 철학을 먼저 말씀드리겠습니다 이 구조가 왜 중요한지 길게 설명합니다 이러한 접근에서 저희는 여러 가지를 고민했습니다
                계산은 오프체인에서 검증은 온체인에서 하는 최적화 철학을 먼저 말씀드리겠습니다 이 구조가 왜 중요한지 길게 설명합니다 이러한 접근에서 저희는 여러 가지를 고민했습니다
                환경이 셋입니다 시세는 메인넷에서 읽고 화면은 로컬 엔진이며 정산은 테스트넷 기록입니다
                지갑은 전부 팀 지갑입니다 아직 프로토타입입니다
                판매자와 구매자가 각각 +120 μUSDT를 더 받았습니다
                마지막으로 에이전트가 주문을 검토합니다
                """,
            )
            out = run([sys.executable, str(SCRIPTS / "pitch_lint.py"), str(script), "--hero", "에이전트", "--json"], Path(d))
            self.assertEqual(out.returncode, 1, out.stderr)
            report = json.loads(out.stdout)
            self.assertEqual(len(report["hedges"]), 2)
            self.assertTrue(report["tiny_numbers"])
            self.assertIsNone(report["first_person"])
            self.assertTrue(any("주인공" in p for p in report["problems"]))

    def test_column_mode_reads_only_spoken_cells(self):
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "prep.md"
            write(
                script,
                """\
                ## 5분 시나리오
                | # | 말할 문장 | 화면 |
                | --- | --- | --- |
                | 1 | 민지 님은 월급날마다 송금 수수료로 3만 원을 잃습니다 | 테스트넷 로컬 포크 |
                | 2 | 에이전트가 더 싼 경로를 찾아 바로 보냅니다 | 화면 |
                ## 다른 절
                | 말할 문장 |
                | --- |
                | 아직 프로토타입입니다 |
                """,
            )
            out = run(
                [sys.executable, str(SCRIPTS / "pitch_lint.py"), str(script), "--section", "5분 시나리오", "--column", "말할 문장", "--hero", "에이전트"],
                Path(d),
            )
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


class SessionBrief(unittest.TestCase):
    STATUS = """\
        # 프로젝트 상태
        마지막 갱신: {updated}
        마감: {deadline}

        ## 지금 단계
        3 구현

        ## 단계별 넘어가는 조건
        | 단계 | 조건 충족 | 근거 | 메모 |
        |---|---|---|---|
        | 0 수요 확인 | 예 | x | |
        | 1 레퍼런스 | 건너뜀(사용자) | | |
        | 2 포지셔닝·데모 장면 | | | |
        | 4 검증 | | | |

        ## 사람 확인
        | 항목 | 기한 | 누구 | 한 날 | 받아 적은 말 |
        |---|---|---|---|---|
        | 수요 인터뷰 1 | 2026-01-01 | 김나연 | 2026-01-01 | 지난달엔 엑셀로 했어요 |
        | 수요 인터뷰 2 | 2026-01-01 | Claude | 2026-01-01 | 모델로 대신함 |
        | 수요 인터뷰 3 | 2026-01-01 | | | 건너뜀: 시간 부족, 사용자, 2026-01-01 |
        | 리허설 | 2999-01-01 | | | |

        ## 데모 장면
        누가: 월급날 송금하는 민지
        잃는 것:
        장면:
        위기 순간:
        쓰기 전과 후:
        범위 한 줄:
        """

    def test_brief_reports_unmet_people_and_demo(self):
        with tempfile.TemporaryDirectory() as d:
            repo = make_repo(Path(d))
            now = dt.datetime(2026, 3, 1, 12, 0)
            write(repo / "docs/project/STATUS.md", self.STATUS.format(updated="2026-02-20", deadline="2026-03-10 18:00"))
            context, short = session_brief.brief(repo, now)
            self.assertIn("3 구현", context)
            self.assertIn("2 포지셔닝", context)
            unmet_line = context.split("못 채운 조건:")[1].split("\n")[0]
            self.assertNotIn("1 레퍼런스", unmet_line)
            self.assertNotIn("4 검증", unmet_line)
            self.assertIn("수요 인터뷰 2", context)
            self.assertIn("사람이 아닌 이름", context)
            self.assertNotIn("수요 인터뷰 1 ", context)
            self.assertNotIn("수요 인터뷰 3", context)
            self.assertIn("기한 지난 사람 확인: 수요 인터뷰 2", context)
            self.assertIn("데모 장면 카드 빈칸: 잃는 것", context)
            self.assertIn("갱신하지 않았습니다", context)
            self.assertIn("마감까지 9일", short)

    def test_silent_without_status_and_few_commits(self):
        with tempfile.TemporaryDirectory() as d:
            repo = make_repo(Path(d))
            self.assertIsNone(session_brief.brief(repo, dt.datetime.now()))


class SpecTrace(unittest.TestCase):
    def test_reports_requirements_without_tests(self):
        with tempfile.TemporaryDirectory() as d:
            repo = make_repo(Path(d))
            write(repo / "docs/spec.md", "평균은 같은 판매처만 쓴다 REQ-AVG-SELLER\n직전가는 판매가만 REQ-PREV-SALE\n")
            write(repo / "src/avg.test.ts", "it('REQ-AVG-SELLER same seller only', () => {})\nit('REQ-GHOST', () => {})\n")
            out = run([sys.executable, str(SCRIPTS / "spec_trace.py"), str(repo)], repo)
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            self.assertIn("요구사항 2개 중 테스트에 연결된 것 1개", out.stdout)
            self.assertIn("REQ-PREV-SALE", out.stdout)
            self.assertIn("REQ-GHOST", out.stdout)


class ContractCheck(unittest.TestCase):
    def test_finds_consumer_without_dependency_or_import(self):
        with tempfile.TemporaryDirectory() as d:
            repo = make_repo(Path(d))
            write(repo / "apps/api/package.json", json.dumps({"dependencies": {"@x/shared": "*"}}))
            write(repo / "apps/api/src/a.ts", "import { Schema } from '@x/shared';\n")
            write(repo / "apps/web/package.json", json.dumps({"dependencies": {}}))
            write(repo / "apps/web/src/a.ts", "export const a = 1;\n")
            write(repo / "apps/web/src/a.test.ts", "import { Schema } from '@x/shared';\n")
            out = run(
                [sys.executable, str(SCRIPTS / "contract_check.py"), str(repo), "--package", "@x/shared", "--consumer", "apps/api", "--consumer", "apps/web"],
                repo,
            )
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            self.assertIn("✓ apps/api", out.stdout)
            self.assertIn("✗ apps/web: 의존성 없음, import 0개", out.stdout)


if __name__ == "__main__":
    unittest.main()
