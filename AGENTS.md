# AGENTS.md — 에이전트 작업 규칙

이 저장소에서 일하는 모든 AI 에이전트(Claude, Codex 등)는 아래 규칙을 따른다. 사용자가 대화에서 다르게 지시하면 그 지시가 우선한다.

## 1. 브랜치

- 브랜치는 `main`, `work`, `feat`, `docs/research-plan` 네 개만 둔다.
- **새 브랜치를 만들지 않는다.** `claude/...`, `codex/...` 같은 자동 생성 브랜치도 만들지 않는다. 작업 환경이 새 브랜치를 요구하면 멈추고 사용자에게 묻는다.
- 작업 종류에 따라 아래 브랜치에 커밋한다.
  - 기획, 유저 플로우, 빌드 계획, 연구 문서 → `work`
  - 앱 코드 구현 → `feat`
- `main`에는 직접 push하지 않는다. `work` 또는 `feat`에서 `main`으로 PR을 연다.
- `docs/research-plan`은 이전 기획 보관용이다. 읽기만 하고 수정하지 않는다.
- 브랜치 삭제, 이름 변경, force push, 히스토리 재작성은 사용자의 명시적 승인 없이 하지 않는다.

## 2. 작업 시작 전

1. 대상 브랜치를 최신으로 맞춘다: `git fetch origin <branch> && git checkout <branch> && git merge --ff-only origin/<branch>`
2. 대상 브랜치가 `main`보다 뒤처져 있으면 `main`을 merge해서 맞춘다 (rebase 금지).
3. 열려 있는 같은 브랜치의 PR이 있으면 새 PR을 만들지 않고 그 PR에 커밋을 더한다.

## 3. 범위

- 요청받은 것만 한다. 요청에 없는 파일, 기능, 폴더를 추가하지 않는다.
- 확정된 기획 문서(`docs/planning/`)의 결정 사항을 임의로 바꾸지 않는다. 바꿀 필요가 있으면 제안만 하고 사용자 확인을 받는다.
- 기존 내용을 삭제하거나 크게 재작성할 때는 먼저 사용자에게 묻는다.

## 4. 커밋과 PR

- 커밋 메시지: `<type>: <한 줄 요약>` (type: `docs`, `feat`, `fix`, `chore`, `refactor`, `test`)
- PR은 `.github/pull_request_template.md` 형식을 따른다.
- 테스트나 확인을 하지 않았으면 했다고 쓰지 않는다. 안 한 것은 안 했다고 적는다.

## 5. 문서

- 문서는 한국어 마크다운으로 쓴다.
- 기획 문서는 `docs/planning/`, 연구·검토 문서는 `docs/research/`에 둔다.
- 파일명은 영문 소문자와 하이픈: 예) `user-flow.md`, `build-plan.md`
