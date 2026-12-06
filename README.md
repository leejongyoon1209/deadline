# DEADLINE

## 서비스 소개

공지사항을 과제로 정리하고 마감과 진행 상황을 관리하는 개인용 웹 서비스입니다. AI가 공지에서 과제 후보를 추출하면 사용자가 원문 근거를 확인하고 수정한 뒤 등록합니다. API 연결 설정이 없어도 규칙 기반 Fallback과 직접 등록으로 사용할 수 있습니다.

## 주요 기능

- 공지 텍스트에서 제목·과목명·마감일·제출 방법·요구사항 추출
- 원문 근거 확인, 후보 수정 및 명시적 등록
- 과제 등록·조회·수정·삭제와 선택 과목명 표시
- 마감 상태, D-day, 마감일순 정렬 및 제출 완료 관리
- 체크리스트 추가·수정·삭제와 진행률 표시
- LLM 호출·실패·검증 제외·Fallback 통계의 SQLite 저장
- DB 상태와 배포 버전을 확인하는 `/health`

로그인과 다중 사용자는 지원하지 않습니다. 로컬 또는 접근이 통제된 개인 환경에서 사용하세요.

## 실행 화면

![배포된 DEADLINE 대시보드](docs/evidence/deployed-service.jpg)

ChatKHU로 테스트용 공지 3건을 분석하고 사용자가 등록한 실제 배포 화면입니다. 첫 번째 공지의 한국어 마감 시각은 등록 결과에 보존되지 않았으며, 자세한 관측 결과와 한계는 [최종 검증 기록](docs/evidence/final-verification.md)에 있습니다. 이전 [Docker 검증 화면](docs/evidence/docker-service.jpg)과 [Fallback 검토 화면](docs/evidence/review-screen.jpg)은 별도 검증 시점의 기록입니다.

## 기술 스택

| 영역 | 기술 |
|---|---|
| Backend | Python 3.13, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| LLM | ChatKHU OpenAI-compatible API, httpx |
| Testing | pytest, FastAPI TestClient, httpx MockTransport |
| Deployment | Docker, Compose, GitHub Actions, Windows Self-hosted Runner 설정 |

## 설치 및 실행

Python 3.13 환경에서 저장소 루트 기준으로 실행합니다.

```bash
git clone https://github.com/leejongyoon1209/deadline.git
cd deadline
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8016
```

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8016
```

[대시보드](http://127.0.0.1:8016)와 [Health](http://127.0.0.1:8016/health)를 엽니다. 포트가 사용 중이면 `--port`를 변경하세요. Windows와 Linux Docker 환경에서 검증했으며 macOS 실행은 미검증입니다.

기본 DB는 `data/deadline.sqlite3`에 생성됩니다. 앱 import만으로 DB를 만들지 않고 애플리케이션 팩토리 실행 시 초기화합니다.

## 환경 변수

| 변수 | 용도 | 기본값 또는 미설정 동작 |
|---|---|---|
| `FACTCHAT_API_KEY` | ChatKHU 인증 키 | 없으면 Fallback |
| `CHATKHU_BASE_URL` | OpenAI 호환 API base URL | 없으면 Fallback |
| `CHATKHU_MODEL` | 계정에서 사용 가능한 텍스트 model ID | 기본 model 없음, 미설정 시 Fallback |
| `DATABASE_PATH` | SQLite 파일 경로 | `data/deadline.sqlite3` |
| `DEPLOYED_COMMIT` | Health에 표시할 배포 commit SHA | `local-unverified` |
| `TZ` | 컨테이너 기본 시간대 | Compose에서 `Asia/Seoul` |

형식은 [.env.example](.env.example)을 참고하세요. 로컬 앱은 프로세스 환경 변수를 사용하며 `.env`를 자동으로 읽지 않습니다. Compose는 `.env` 값을 치환에 사용할 수 있습니다. 실제 키와 `.env`는 Git에 추가하지 마세요.

공개 제공사 문서의 base URL은 `https://factchat-cloud.mindlogic.ai/v1/gateway`입니다. 계정의 모델 목록에서 실제 `id`를 확인하고 사용하세요. [API 개요](https://docs.mindlogic.ai/docs/khu/api-gateway/getting-started/overview), [인증](https://docs.mindlogic.ai/docs/general/api-gateway/getting-started/authentication), [모델 목록](https://docs.mindlogic.ai/docs/general/api-gateway/getting-started/models)을 참고하세요.

## 핵심 업무 규칙

| 항목 | 동작 |
|---|---|
| 제목 | 앞뒤 공백 제거, 빈 값 거부 |
| 과목명 | 선택 입력, 빈 값은 미지정 |
| 날짜·시각 | `YYYY-MM-DD`, `HH:MM` 또는 `HH:MM:SS`, 실제 달력 검증 |
| 날짜만 있는 마감 | 서울 기준 당일 `23:59:59.999999` |
| 분 단위 시각 | 초와 마이크로초를 0으로 처리 |
| 기한 초과 | 미완료이며 현재 시각이 마감 시각보다 클 때 |
| 마감 임박 | 미완료이며 남은 시간 0~72시간, 양 끝 포함 |
| 제출 완료 | 마감일보다 우선하며 체크리스트 100%와 별개 |
| D-day | 서울 기준 달력 날짜 차이 |
| 정렬 | 미완료 먼저, 마감 시각·ID 순 |
| 진행률 | 완료 항목/전체 항목, 빈 목록 0%, 화면 백분율은 정수 버림 |

입력·표시는 `Asia/Seoul`, 시각 저장은 UTC를 사용합니다. 현재 시각이 필요한 도메인 함수는 시간대가 있는 `now`를 인자로 받습니다.

## LLM 응답 검증 및 Fallback

LLM은 공지의 정보를 구조화하는 데만 사용합니다. 상태·D-day·진행률은 Python이 계산합니다.

1. JSON 구문과 필드 구조를 검사합니다.
2. 인용 근거가 원문에 존재하고 값이 그 근거에서 확인되는지 검사합니다.
3. 날짜·시각을 검증하고 중복 체크리스트를 제거합니다.
4. 연도 누락·여러 날짜·지원하지 않는 명시적 시간대는 임의로 확정하지 않습니다.
5. JSON 구문 오류만 한 번 재시도합니다. 키·설정 누락이나 호출 실패 시 규칙 기반 Fallback을 사용합니다.
6. 결과는 후보로 표시하며 사용자가 확인하고 등록하기 전에는 과제를 저장하지 않습니다.

Fallback은 명시적 날짜와 목록 표현 등을 찾습니다. 제목이나 과목명 등 불확실한 후보는 원문과 비교해 수정하세요.

배포된 서비스에서 `gpt-6.2-sol`로 실제 테스트용 공지 3건을 분석했습니다. 누적 통계는 호출 3·실패 0·검증 제외 1·Fallback 0입니다. 첫 공지의 정확한 한국어 시각이 날짜 전용 마감으로 저장된 한계가 있으며, 원본 모델 응답과 필드별 제외 기록이 없어 제외 1항목의 원인은 확정할 수 없습니다. 등록 전 마감 시각까지 확인하세요.

Mock과 실제 키 없는 Docker 환경의 Fallback도 검증했습니다. [실제 LLM·DB 확인 결과](docs/evidence/final-verification.md#실제-llm-검증)와 [이전 검증 기록](docs/evidence/verification.md)을 참고하세요.

## 테스트 실행 및 TDD

개발 의존성을 설치하고 전체 테스트를 실행합니다.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Linux/macOS에서는 `.venv/bin/python`을 사용합니다. main `9ed7913` 기준 Windows 로컬과 [GitHub-hosted Linux CI #5](https://github.com/leejongyoon1209/deadline/actions/runs/47628875599)에서 각각 **83개 통과**를 확인했습니다. 이전 Linux Docker 테스트 이미지에서는 82개가 통과했습니다. Starlette/AnyIO deprecation warning 1건이 있습니다.

단위 테스트는 순수 로직을, 통합 테스트는 임시 SQLite와 프로세스 내부 API를 검사합니다. 외부 호출은 주입한 가짜 함수와 MockTransport로 대체하며 일반 pytest에서 실제 LLM을 호출하지 않습니다.

핵심 기능은 실패 테스트 → RED 확인 → `test:` 커밋 → 최소 구현 → 전체 GREEN → `feat:`/`fix:` 커밋 순서로 개발했습니다. [TDD 이력](docs/evidence/tdd.md), [규칙·테스트 대응표](docs/evidence/verification.md), [리뷰·수정 기록](docs/reviews/results.md), [AGENTS.md](AGENTS.md)를 확인할 수 있습니다.

## Docker 및 CI/CD

### Docker Compose

```bash
docker compose up -d --build
docker compose ps
```

기본 주소는 [127.0.0.1:8000](http://127.0.0.1:8000)입니다. 기존 서비스의 포트·컨테이너 이름과 충돌하지 않는지 먼저 확인하세요. `deadline-hw6-data` Volume이 `/data/deadline.sqlite3`를 보관합니다. 데이터 유지가 필요하면 `docker compose down -v`를 사용하지 마세요.

로컬 Docker에서 이미지 빌드·비루트 실행·컨테이너 교체 후 Volume 유지·격리된 Health 실패 롤백을 검증했습니다. [Docker 검증 기록](docs/evidence/docker-validation.md)에 범위와 한계를 기록했습니다.

### GitHub Actions

`.github/workflows/deploy.yml`은 PR 테스트와 main의 `test → build → deploy` 의존성을 구성합니다. build는 test, deploy는 build의 성공이 필요합니다. 배포 설정은 Docker Hub와 Windows/X64 Self-hosted Runner를 사용합니다.

| 설정 종류 | 이름 |
|---|---|
| GitHub Secrets | `DOCKERHUB_TOKEN`, `FACTCHAT_API_KEY` |
| GitHub Variables | `DOCKERHUB_IMAGE`, `DOCKERHUB_USERNAME`, `CHATKHU_BASE_URL`, `CHATKHU_MODEL`, 선택 `DEPLOY_PYTHON_PATH` |
| GitHub Environment | `personal-hw6` |

API 키는 test/build에 전달하지 않고 deploy에서 주입합니다. 이미지 revision과 `/health`의 DB·commit SHA를 검사하며, 새 버전이 실패하면 이전 컨테이너·설정으로 복구합니다. Windows 배포는 기존 Python 3.13을 사용하며 새 Python을 설치하지 않습니다. 기본 경로가 다르면 Variable `DEPLOY_PYTHON_PATH`에 실행 파일의 절대 경로를 지정하세요.

main `9ed7913`의 [성공 실행 #5](https://github.com/leejongyoon1209/deadline/actions/runs/47628875599)에서 test·build·deploy가 모두 성공했습니다. 같은 SHA의 [차단 실행 #6](https://github.com/leejongyoon1209/deadline/actions/runs/47629732196)은 `gate_failure=true`의 실제 테스트 실패로 build·deploy가 skipped됐습니다. 이후 [수동 정상 실행 #7](https://github.com/leejongyoon1209/deadline/actions/runs/47630007832)도 모두 성공했습니다. [성공 화면](docs/evidence/actions-success.png), [차단 화면](docs/evidence/actions-blocked.png), [배포 구성](docs/deployment.md), [설정 안내](docs/external-setup.md)를 참고하세요.

로그인 기능이 없으므로 호스트 포트는 loopback에만 게시합니다. 원격 접속은 SSH 터널 또는 통제된 VPN을 사용하고 공개 인터넷에 무인증으로 노출하지 마세요.

### 개발·검증 기록

| 기록 | 링크 |
|---|---|
| 저장소·워크플로 | [GitHub Repository](https://github.com/leejongyoon1209/deadline), [Actions](https://github.com/leejongyoon1209/deadline/actions), [workflow](.github/workflows/deploy.yml) |
| 병합 PR | [서비스 구현 #1](https://github.com/leejongyoon1209/deadline/pull/1), [Windows 배포 수정 #2](https://github.com/leejongyoon1209/deadline/pull/2) |
| 에이전트 규칙·사전 계획 | [AGENTS.md](AGENTS.md), [설계](docs/design.md), [계획](docs/plan.md) |
| TDD·리뷰 | [TDD 기록](docs/evidence/tdd.md), [리뷰 및 수정](docs/reviews/results.md), [리뷰 수정 커밋](https://github.com/leejongyoon1209/deadline/commit/109415b) |
| 실제 검증·공개 파일 점검 | [최종 검증](docs/evidence/final-verification.md), [파일·이력 점검](docs/publication-audit.md) |

## 프로젝트 구조

```text
app/
  main.py              # FastAPI 팩토리와 HTTP API
  deployment.py        # Health·SHA 기반 배포와 복구
  domain/              # 입력·상태·D-day·진행률·추출 검증
  adapters/            # SQLite 저장소와 ChatKHU 클라이언트
  static/              # HTML·CSS·JavaScript 대시보드
tests/
  unit/                # 순수 로직과 Mock 응답
  integration/         # 임시 DB·API·화면 진입
  deployment/          # 배포 제어와 workflow 검사
docs/
  design.md            # 개발 전 설계
  plan.md              # 개발 계획
  evidence/            # 실제 검증·TDD 기록
  reviews/             # 서브에이전트 리뷰와 수정
.github/workflows/     # CI/CD
Dockerfile
compose.yaml
requirements.txt
requirements-dev.txt
AGENTS.md
```
