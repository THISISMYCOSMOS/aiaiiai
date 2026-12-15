"""project-guard 스크립트가 함께 쓰는 설정 읽기와 git 도우미.

설정 파일은 저장소 안 `docs/project/guard.json`이다. 없으면 기본값을 쓴다.
표준 라이브러리만 쓴다.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

DEFAULTS: dict = {
    # STATUS.md 가 없는 활발한 저장소에서 만들자고 제안할지 (false 면 조용히)
    "status_nudge": True,
    # 커밋 크기 관문: 생성 파일·잠금 파일을 뺀 추가+삭제 줄 수
    "commit_max_lines": 1500,
    "commit_ignore": [
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "poetry.lock",
        "Cargo.lock",
        "uv.lock",
        "*.min.js",
        "*.map",
        "*.snap",
        "dist/*",
        "build/*",
        "*/dist/*",
        "*/build/*",
        "*.svg",
    ],
    # 발표 대본 점검
    "pitch": {
        "syllables_per_second": 4.5,
        "hero": ["에이전트", "agent", "AI"],
        "person": ["사용자", "고객", "한 사람", "님", "씨", "분이", "분은"],
        "hedges": [
            "테스트넷",
            "테스트 키",
            "테스트 지갑",
            "팀 지갑",
            "로컬",
            "mock",
            "목업",
            "모의",
            "포크",
            "실측 아님",
            "아직",
            "프로토타입",
            "다만",
            "한계",
            "합성",
            "추정",
            "가정",
            "라고 읽습니다",
            "옛 이름",
        ],
        "max_hedges_per_5min": 2,
        "hero_deadline_seconds": 45,
        "person_deadline_seconds": 30,
    },
    # 공유 계약을 쓰는지 확인할 소비처
    "contracts": [],
    # 명세 요구사항과 테스트 연결
    "spec_trace": {
        "spec_globs": ["docs/**/*.md"],
        "test_globs": [
            "**/*.test.*",
            "**/*.spec.*",
            "**/test_*.py",
            "**/*_test.py",
            "**/*_test.go",
            "**/*.t.sol",
        ],
        "id_pattern": r"REQ-[A-Za-z0-9][A-Za-z0-9_.-]*",
    },
}

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", "target"}


def git(args: list[str], cwd: str | Path) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if out.returncode != 0:
        return ""
    return out.stdout


def repo_root(cwd: str | Path) -> Path | None:
    top = git(["rev-parse", "--show-toplevel"], cwd).strip()
    return Path(top) if top else None


def _merge(base: dict, extra: dict) -> dict:
    merged = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(root: Path | None) -> dict:
    config = DEFAULTS
    if root is not None:
        path = root / "docs" / "project" / "guard.json"
        if path.is_file():
            try:
                config = _merge(DEFAULTS, json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError) as err:
                config = dict(DEFAULTS)
                config["_config_error"] = f"{path}: {err}"
    return config


def walk_files(root: Path, globs: list[str]) -> list[Path]:
    """glob 목록에 맞는 파일을 무시 폴더를 빼고 찾는다."""
    found: set[Path] = set()
    for pattern in globs:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(root).parts
            if any(part in SKIP_DIRS for part in rel_parts):
                continue
            found.add(path)
    return sorted(found)


def env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip() not in ("", "0", "false", "no")
