# DEADLINE — AI 기반 과제·일정 관리

교수님의 공지사항에서 과제명, 선택 과목명, 마감일, 제출 방법, 요구사항을 추출하고 사용자가 확인·수정한 뒤 등록하는 개인용 웹 서비스다.

**현재 단계는 초기 설정이다. 서비스 코드, 테스트 코드, Docker 이미지, 워크플로는 아직 없다. 실행 가능한 웹 서비스로 설명하지 않는다.**

## 문서

- [에이전트 규칙](AGENTS.md)
- [개발 전 설계](docs/design.md): 시간 경계, 스키마, LLM·Fallback 계약, 접근 제한
- [개발 계획](docs/plan.md): 환경 조사, TDD 중단점, 실제 LLM 검증, 배포 및 제출 증빙

## 목표 기능과 기술

- 공지 분석, 원문 근거 검토, 과제 등록·조회·수정·삭제
- 선택 과목명 입력과 대시보드 표시
- 마감 임박·기한 초과·제출 완료, D-day, 체크리스트 진행률
- LLM 실패 시 규칙 기반 Fallback과 운영 통계
- FastAPI, HTML/CSS/JavaScript, SQLite, pytest
- ChatKHU OpenAI-compatible API, Docker, GitHub Actions, Docker Hub

계정·다중 사용자·알림·LMS 연동은 MVP 범위에 포함하지 않는다. 공개 인터넷에 인증 없이 노출하지 않고, 로컬 접속 또는 통제된 SSH/VPN 접속을 사용한다.

## 초기 개발 환경 구성

초기 확인 환경은 Windows, Python 3.13.5다. 프로젝트 전용 `.venv`를 사용한다. 시스템에 설치된 FastAPI 등을 프로젝트 의존성이 갖춰졌다는 근거로 사용하지 않는다.

PowerShell에서 다음을 실행한다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest --version
.\.venv\Scripts\python.exe -m pytest --collect-only -q tests
```

지금은 테스트가 없으므로 마지막 명령은 `no tests collected`, 종료 코드 5가 예상된다. 이는 초기 상태 설명이며 RED 또는 GREEN 증거가 아니다. 첫 테스트는 초기 커밋 완료와 사용자의 RED 진행 확인 이후 작성한다.

Linux/macOS에서는 `.venv/bin/python`을 사용한다. 해당 운영체제와 다른 사용자의 재현은 아직 검증하지 않았다. 패키지 설치에는 패키지 저장소 접근이 필요하다. 실제 서비스 실행 명령은 구현·검증 후 추가한다.

## 연결 설정 계약

`.env.example`은 형식 예제이며 현재 이를 읽는 서비스 코드는 없다. 실제 키를 예제 파일에 넣지 않는다.

| 설정 | 의미 | 현재 확인 상태 |
|---|---|---|
| `FACTCHAT_API_KEY` | ChatKHU 인증 키 | 초기 조사 프로세스에 없음. 값은 조회·기록하지 않음 |
| `CHATKHU_BASE_URL` | 확인된 API 주소 | 미확인, 예제 값 비움 |
| `CHATKHU_MODEL` | 확인된 model ID | 미확인, 예제 값 비움 |
| `TZ` | 입력·표시 시간대 | `Asia/Seoul` |
| `DATABASE_PATH` | SQLite 위치 | 로컬 예시만 있음. DB는 아직 생성하지 않음 |
| `DEPLOYED_COMMIT` | 실제 배포 commit SHA | 아직 배포하지 않음 |

실제 LLM은 일반 pytest에서 호출하지 않는다. Mock 검증 후 별도 단계에서 실제 공지 3~5건을 분석하고 결과·근거·운영 통계를 기록한다. 키가 없으면 실제 API 검증을 완료했다고 보고하지 않는다.

## Git 초기화와 작업 방식

현재 폴더는 새 프로젝트이며 아직 Git 저장소가 아니다. 기존 HW3 저장소에 덮어쓰거나 그 remote를 자동 재사용하지 않는다. 에이전트는 커밋·push를 실행하지 않는다.

초기 설정 결과를 검토한 사용자가 아래 명령으로 기준 커밋을 만든다. 저장소 링크가 정해지지 않아 remote 추가와 push 명령은 포함하지 않는다.

```powershell
Set-Location -LiteralPath 'C:\Users\bidak\오픈소스'
git init -b main
$initialFiles = @(
    '.gitignore', '.dockerignore', '.env.example',
    'AGENTS.md', 'README.md', 'pyproject.toml', 'requirements-dev.txt',
    'docs/design.md', 'docs/plan.md',
    'docs/evidence/.gitkeep', 'docs/reviews/.gitkeep',
    'app/domain/.gitkeep', 'app/services/.gitkeep',
    'app/adapters/.gitkeep', 'app/static/.gitkeep',
    'tests/unit/.gitkeep', 'tests/integration/.gitkeep',
    'tests/deployment/.gitkeep', 'migrations/.gitkeep',
    'scripts/.gitkeep', '.github/workflows/.gitkeep'
)
git add -- $initialFiles
git diff --cached --check
git diff --cached --stat
git diff --cached --name-only
git status --short
```

위 목록과 staged diff를 검토해 실제 키·`.venv`·데이터가 없는지 확인한 뒤 진행한다. 검사 명령에 오류가 있으면 먼저 해결한다.

```powershell
git commit -m "chore: initialize deadline project"
git switch -c feat/assignment-validation
git status --short --branch
```

초기 커밋만 main의 기준점으로 둔다. 이후 핵심 기능은 feature branch에서 테스트 커밋과 구현 커밋을 분리하고 PR로 병합한다. 첫 RED는 사용자 확인 이후 시작한다. RED 후에도 테스트 커밋과 GREEN 진행 확인을 다시 기다린다.

## HW3와 배포 상태

기존 HW3 자료에서 Windows Self-hosted Runner 폴더와 CI/CD 설정 흔적을 확인했다. 현재 Docker CLI는 설치되어 있지만 엔진 연결은 실패했다. Runner 서비스 조회는 권한 제한으로 실패했으며 온라인 상태는 미확인이다. 기존 운영 서비스는 변경하지 않았다.

배포 방식은 HW3 환경의 실제 사용 가능성을 확인한 후 결정한다. 새 서비스용 포트·컨테이너·Volume을 분리하고, 실제 배포 워크플로의 build·deploy가 테스트 실패로 차단된 증거를 확보한다. 단순 브랜치 조건의 skip은 증거로 인정하지 않는다.

## 검증 및 제출 상태

| 항목 | 현재 상태 |
|---|---|
| 로컬 pytest 설치·설정 | 설치·설정 확인 완료. 수집 0건·종료 코드 5, 업무 테스트 없음 |
| 다른 사용자의 README 실행 | 미실시 |
| 실제 LLM·Fallback 실행 | 미실시 |
| 서비스 실행·배포·롤백 | 미실시 |
| GitHub Repository 및 병합 PR 링크 | 미정 |
| 서브에이전트 리뷰·수정 커밋 | 미실시 |
| 2페이지 보고서·제출 ZIP | 미작성 |

최종 제출물과 검증 절차는 [개발 계획](docs/plan.md)에 명시한다. 확인하지 않은 성공·오류·실행 결과는 작성하지 않는다.
