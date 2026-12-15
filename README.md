# aiaiiai

개인 작업 방식을 Claude Code 플러그인으로 묶은 저장소다.

## project-guard

2026년 회고에서 확인한 약점을 기억 대신 장치로 막는 플러그인이다. 규칙의 내용은 기존 `project` 스킬에 있고, 이 플러그인은 그 규칙이 제때 지켜지게 한다.

| 약점 (2026 회고) | 장치 | 종류 | 판정 |
|---|---|---|---|
| 스킬이 스스로 켜지지 않음, `STATUS.md`가 6개 저장소 어디에도 없음 | `session_brief.py` | SessionStart 훅 | 결정적 |
| 사람 시험을 적어 두고 하지 않음 (Proof Kit X1·X3 0건) | `session_brief.py --stop`, `사람 확인` 표 | Stop 훅 + 템플릿 | 빈칸은 결정적, 내용은 사람이 판단 |
| 리뷰할 수 없는 크기의 커밋 (CatchCatch b9aae3d, 잠금 파일 제외 24,182줄) | `commit_size_gate.py` | PreToolUse 훅 (`git commit`) | 결정적 |
| 마감 쏠림 (HSK 내 커밋 49개 중 47개가 마감 전 22시간) | `session_brief.py`, `repo_shape.py` | 훅 + 스크립트 | 결정적 |
| 명세가 검사로 바뀌지 않음 (CatchCatch 명세 1,458줄) | `spec_trace.py` | 스크립트 | ID 연결은 결정적, 의미는 사람이 판단 |
| 공유 계약을 소비처가 안 씀 (Drivacy web·mobile) | `contract_check.py` | 스크립트 | 결정적 |
| 대본에서 주인공·사람이 늦게 나오고 단서가 흩어짐 (HSK) | `pitch_lint.py`, `pitch-check` 스킬 | 스크립트 + 스킬 | 시각·횟수는 결정적, 장면은 사람이 판단 |
| 수요·주인공·데모 장면·비용을 마지막 15%에 정함 | `week-one` 스킬, 데모 장면 카드 | 스킬 + 템플릿 | 칸 유무는 결정적 |
| 회고 자체의 오류 (의도된 목업을 결함으로, 다시 셀 수 없는 숫자, 귀속) | `retro` 스킬 | 스킬 | 절차 |

### 설치

Claude Code 안에서:

```
/plugin marketplace add THISISMYCOSMOS/aiaiiai
/plugin install project-guard@aiaiiai
```

훅은 `python3`(3.9 이상, 표준 라이브러리만)로 돈다. Windows에서는 WSL 안의 Claude Code에서 쓴다.

### 쓰는 법

1. 새 프로젝트에서 `/project-guard:start`를 부른다. `docs/project/STATUS.md`가 생기고, 그때부터 세션마다 훅이 지금 단계와 빈칸을 알려 준다.
2. 첫 주에는 `/project-guard:week-one`으로 사람 인터뷰, 한 문장 재진술, 주인공 빼기, 데모 장면, 요청당 비용을 채운다.
3. 대본과 덱이 나오면 `/project-guard:pitch-check`.
4. 끝나면 `/project-guard:retro`.

점검 스크립트는 혼자도 돈다.

```
python3 plugins/project-guard/scripts/pitch_lint.py 대본.md --hero 에이전트
python3 plugins/project-guard/scripts/spec_trace.py .
python3 plugins/project-guard/scripts/contract_check.py . --package @app/shared --consumer apps/web
python3 plugins/project-guard/scripts/repo_shape.py . --deadline "2026-12-03 13:00" --author cosmos
python3 plugins/project-guard/scripts/commit_size_gate.py --check .
python3 plugins/project-guard/scripts/session_brief.py --print .
```

설정은 저장소의 `docs/project/guard.json`이다. 기본값은 `scripts/_common.py`의 `DEFAULTS`에 있다.

### 실제 저장소에 돌려 본 결과

| 스크립트 | 대상 | 결과 |
|---|---|---|
| `commit_size_gate.py` | CatchCatch `b9aae3d` 재현 | 막음: 잠금·생성 파일 13개 제외 24,132줄 |
| `pitch_lint.py` | HSK `pitch-prep.md` 5분 시나리오 | 한 사람 0:44 등장, 단서 문장 3개, 체감 안 되는 숫자 2개 |
| `contract_check.py` | Drivacy `@drivacy/shared` | backend 통과, web·mobile 의존성·import 0 |
| `repo_shape.py` | HSK, 마감 12/3 13:00, 작성자 cosmos | 마감 전 24시간에 48개 중 47개 |

### 테스트

```
python3 -m unittest discover -s plugins/project-guard/tests
```

### 기존 project 스킬

고칠 곳 제안은 [docs/project-skill-changes.md](docs/project-skill-changes.md)에 있다.
