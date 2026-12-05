# DEADLINE 개발 계획과 초기 조사

작성 기준: 2026-12-06, Asia/Seoul. 사용자 승인 수정 사항을 반영했다. 계획과 실제 수행 결과를 구분한다.

## 1. 현재 승인 범위와 중단점

이번 작업은 기존 환경의 읽기 전용 조사, AGENTS·설계·계획·README 작성, 제외 규칙·빈 디렉터리·pytest 최소 환경 구성까지다.

비즈니스 로직, 첫 과제명·마감일 테스트, 실제 ChatKHU 호출, Git 초기화·브랜치 변경·커밋·push, Docker 실행·배포는 수행하지 않는다. 초기 설정 결과를 보고하고 중단한다. 사용자가 결과를 검토하고 초기 커밋을 완료한 뒤 첫 RED 진행을 확인해야 한다.

## 2. 승인 수정 사항 반영

| 수정 사항 | 반영 계획 |
|---|---|
| 실제 LLM 검증 | Mock 검증 뒤 실제 공지 3~5건을 분석, 원문 대조·실측 통계·개선 전후 기록 |
| 실제 실행의 발견 사항 | 채택한 문제마다 실패 테스트·test commit·확인·수정·fix commit |
| 선택 과목명 | DB·API·LLM·등록·수정·대시보드 전체에 `course`, 근거 없으면 직접 입력 |
| 규모 관리 | 작은 domain/services/adapters 구조, 범용 추상 계층 생략 |
| HW3 조사 우선 | Windows Runner·Docker 흔적 조사 후 가장 단순한 실제 배포 방식 결정 |
| 차단 증명 강화 | 실제 대상 build·deploy가 실행 가능한 main 실행에서 test 실패로 차단됨을 확인 |
| 제출물 구체화 | 아래 제출 목록·증거 확보 계획에 반영 |
| 언어 | 문서·보고·리뷰 한국어, 식별자·커밋 메시지 영어 |

## 3. 개발 환경 조사 결과

실제 비밀 값은 출력하지 않았다. 연결 변수는 현재 프로세스의 설정 여부만 검사했다. 다른 셸·GitHub Secrets·별도 설정 파일에 값이 없다고 단정하지 않는다.

| 항목 | 확인 결과 | 한계 또는 후속 조치 |
|---|---|---|
| 작업 폴더 | `C:\Users\bidak\오픈소스`, 조사 시작 시 항목 0개 | 기존 프로젝트 파일이 없는 새 위치 |
| Git 저장소 | 시작 시 `git rev-parse` 실패, 저장소 아님 | 초기화는 사용자가 수행 |
| 상위 AGENTS | 확인한 상위 경로에 파일 없음 | 새 AGENTS.md 적용 |
| Python | 3.13.5, Windows | Docker·CI와 버전 호환성은 후속 확인 |
| Git | 2.51.0.windows.2 | 전역 user.name/user.email 설정 존재 여부만 확인 |
| SQLite | 기본 Python의 sqlite3 3.49.1 | DB 파일·스키마는 아직 없음 |
| Docker CLI | 29.8.2 | 엔진 연결과 별개 |
| Docker Compose | v5.5.1 | 실제 실행 미실시 |
| Docker context | `desktop-linux` | Linux Engine named pipe 연결 실패 |
| GitHub CLI | PATH에서 `gh` 미발견 | 설치는 수행하지 않음. 추후 웹 또는 연결 도구 사용 가능 |
| uv | PATH에서 미발견 | 필수 아님. venv·pip 사용 |
| pytest | 초기 기본 Python에 없음 | 새 `.venv`에 9.2.0 설치 |
| 시간대 | 기본 Python과 새 `.venv`에서 `Asia/Seoul` 확인 | 새 `.venv`의 tzdata는 2026.6 |
| 개발 의존성 | `.venv` 설치 후 pip check 정상 | requirements-dev.txt에 직접·전이 의존성 고정 |
| 기존 기본 Python 패키지 | FastAPI 0.120.4, httpx 0.28.1, uvicorn 0.38.0 발견 | 새 `.venv`에 설치한 것으로 취급하지 않음 |
| ChatKHU 설정 | 현재 프로세스에서 세 변수 모두 미설정 | 키 값·endpoint·model·응답 계약 미확인 |

`.venv`는 이 프로젝트에서만 사용한다. 기본 Python·기존 가상환경·전역 Git 설정은 변경하지 않았다. 테스트 설치에만 패키지 저장소를 사용했고 LLM은 호출하지 않았다.

## 4. HW3 조사와 재사용 판정

읽기 전용으로 다음 흔적을 확인했다.

- 후보 위치: `C:\Users\bidak\오픈소스 과제\오픈소스2` 및 하위 `upload`.
- HW3 이름의 제출 자료와 기존 Dockerfile이 있다.
- `upload/.git/config`의 origin은 `https://github.com/leejongyoon1209/Spam-Detection-Web-App.git`이다. 이는 HW3 후보 주소이며 DEADLINE 저장소 링크가 아니다. 원격 접근·권한은 검증하지 않았다.
- 기존 Dockerfile의 기반 이미지는 `python:3.12-slim`으로 선언되어 있다. 이미지가 현재 실행 가능한지 확인하지 않았다.
- 기존 CI는 ubuntu-latest, CD는 `[self-hosted, windows, x64]` 라벨을 선언한다.
- CD에는 workflow_run, 성공 결론 확인, loopback 주소, Health·rollback 관련 표현이 있다. 실제 복구 동작을 검증한 것은 아니다.
- 확인한 CI/CD 파일에서 pytest 표현 및 직접적인 Volume 옵션은 발견하지 못했다. 간접 스크립트와 실제 서버 설정까지 없다고 단정하지 않는다.
- `actions-runner` 폴더, `.runner` 설정 파일과 Windows Runner 압축 파일이 존재한다. 자격 증명 파일은 읽지 않았다.
- 현재 조회 범위에서 Runner·Docker Desktop 프로세스를 관찰하지 못했다. 서비스 조회는 권한 제한으로 실패했으므로 서비스 설치·실행 상태는 미확인이다.
- 기존 저장소의 Git 상태·브랜치 조회는 종료 코드 128로 실패했다. 기존 저장소가 깨끗하다고 보고하지 않으며 수정하지 않는다.

**판정: 호스트·설정 재사용 후보는 확인했지만, 실제 재사용 가능 여부는 미확인이다.**

후속 배포 준비에서 다음을 확인한다.

1. Docker Desktop/Engine의 사용 가능 상태와 기존 컨테이너·게시 포트·Volume 목록.
2. Runner 온라인 여부, 서비스 권한, 등록 대상이 새 저장소에도 유효한지 여부.
3. 기존 서비스와 충돌하지 않는 새 컨테이너·loopback 포트·Volume.
4. Docker Hub push/pull 권한과 GitHub Secrets 설정 가능 여부.
5. 호스트 방화벽·프록시·원격 접속 제한.

Windows 호스트가 사용 가능하면 PowerShell 배포가 우선 후보다. 기존 저장소 전용 Runner를 새 저장소 Runner로 간주하지 않는다. 추가 등록이 필요하면 기존 Runner를 덮어쓰지 않는다. 별도 환경이 꼭 필요한 경우에만 검토한다. 이번 초기 설정에서 엔진·Runner를 시작하거나 서비스를 변경하지 않는다.

## 5. 프로젝트 구조와 최소 환경

현재는 아래 위치에 빈 `.gitkeep`만 둔다. 앱·테스트 Python 파일은 없다.

```text
app/{domain,services,adapters,static}/
tests/{unit,integration,deployment}/
migrations/
scripts/
.github/workflows/
docs/{evidence,reviews}/
```

`pyproject.toml`은 pytest 탐색 경로와 marker만 설정한다. `requirements-dev.txt`는 현재 설치한 pytest·tzdata와 전이 의존성을 고정한다. 웹 런타임 의존성, Dockerfile, compose, workflow, 배포 스크립트는 후속 단계에서 작성한다.

초기 확인 명령:

- `.\.venv\Scripts\python.exe -m pip check`
- `.\.venv\Scripts\python.exe -m pytest --version`
- `.\.venv\Scripts\python.exe -m pytest --collect-only -q tests`

실제 초기 검증 결과:

- pip check: `No broken requirements found.`, 종료 코드 0.
- pytest 버전: 9.2.0.
- pytest 수집: `no tests collected`, pytest 자체 종료 코드 5를 별도로 확인했다.
- 프로젝트 Python 소스·테스트 파일: 0개. Git 초기화·실제 `.env`·DB 생성 없음.
- 문서·설정·빈 디렉터리 표식 21개를 UTF-8로 읽었고, pyproject TOML과 로컬 문서 링크 4개를 확인했다.
- requirements-dev.txt의 고정 버전과 실제 `.venv` 설치 버전이 일치한다.
- README의 초기 git add 목록 21개가 실제 제출 후보 파일과 정확히 일치한다. `.venv`는 포함하지 않는다.
- 알려진 키·개인 키 형식의 단순 패턴 점검에서 발견 0건이었다. 모든 비밀 형식의 부재를 보증하는 검사는 아니다.

테스트 0건은 RED/GREEN이 아니다. 빈 상태를 숨기려고 통과 테스트를 추가하지 않았다. 저장소를 초기화하지 않았으므로 Git의 실제 ignore 동작·staged diff 확인은 사용자 초기화 이후에 한다. Docker 이미지의 제외 규칙 적용은 실제 build 단계에서 검증한다.

## 6. TDD 진행과 커밋 계획

각 단위는 RED 작성 → 의도된 실패 확인 → 사용자 test commit → GREEN 진행 확인 → 최소 구현 → 전체 pytest → 사용자 feat/fix commit 순서다. 각 RED 이후 멈추며, 이번 계획 승인으로 이후 모든 GREEN까지 승인받았다고 해석하지 않는다.

| 순서 | 기능과 검증 | 테스트 커밋 예시 | 구현 커밋 예시 |
|---|---|---|---|
| 0 | 현재 초기 설정 | 업무 테스트 없음 | `chore: initialize deadline project` |
| 1 | 제목·유효 날짜·마감 정규화 | `test: define assignment input validation` | `feat: validate assignment inputs` |
| 2 | 상태·D-day·주입 시각 경계 | `test: cover deadline status boundaries` | `feat: calculate deadline status and d-day` |
| 3 | 체크리스트 진행률·정렬 | `test: cover progress and task ordering` | `feat: calculate progress and sort tasks` |
| 4 | 과목명 포함 추출 계약·원문 근거 검증 | `test: reject unsupported extraction fields` | `feat: validate extraction evidence` |
| 5 | 날짜·요구사항 Fallback | `test: define fallback extraction behavior` | `feat: extract fallback candidates` |
| 6 | 주입 호출·재시도·통계 | `test: cover extraction failures and metrics` | `feat: orchestrate extraction and metrics` |
| 7 | SQLite 스키마·저장·트랜잭션 | `test: cover sqlite assignment persistence` | `feat: persist assignments in sqlite` |
| 8 | 선택 과목명 포함 CRUD·검토 후 등록 API | `test: cover reviewed assignment registration` | `feat: expose assignment management api` |
| 9 | 등록·수정·대시보드·통계 화면 | `test: cover assignment review flow` | `feat: add deadline management interface` |
| 10 | 실제 LLM 검증 발견 사항 | `test: reproduce observed extraction defect` | `fix: correct observed extraction defect` |
| 11 | Health·Volume·배포 제어·복구 | `test: cover deployment health failures` | `feat: add verified deployment and rollback` |
| 12 | 리뷰에서 채택한 결함 | 구체적 결함별 `test:` | 구체적 결함별 `fix:` |

각 행은 사용자 확인이 가능한 작은 단위로 나눈다. 실제 LLM에서 문제가 발견되지 않으면 결함이나 RED/fix 커밋을 만들지 않는다. 화면 자동 검증 도구는 실제 필요와 환경을 확인한 뒤 최소로 선택하고, 재현 가능한 수동 수용 절차도 남긴다.

커밋은 사용자가 수행한다. 파일별 stage, staged diff 검토, 영어 커밋 메시지를 안내한다. 테스트·구현을 함께 stage하지 않는다. 환경 오류나 테스트 0건을 RED/GREEN 증거로 제출하지 않는다.

## 7. 다음 첫 RED의 구체적 범위

아직 파일을 만들지 않은 계획이다. 초기 커밋과 사용자의 RED 진행 확인 뒤 `tests/unit/`에 작성한다.

| 대상 | 예상 테스트 |
|---|---|
| 제목 | 정상 제목 유지, 앞뒤 공백 제거, 빈 문자열 거부, 공백·탭·줄바꿈만 있는 값 거부 |
| 날짜 형식 | 연도 포함 정상 날짜, 잘못된 형식 거부 |
| 달력 | 윤년 2/29 허용, 비윤년 2/29·4/31·13월 거부 |
| 시각 | 정상 HH:MM·HH:MM:SS, 24:00·잘못된 분·초 거부 |
| 날짜만 | 서울 당일 마지막 마이크로초로 정규화, 날짜 전용 구분 유지 |
| 시각 있음 | 분 단위 입력은 초 0, 서울에서 UTC 변환 보존 |

이 단위에서는 DB·FastAPI·LLM을 사용하지 않는다. 현재 시각이 필요한 상태/D-day 테스트는 다음 단위로 둔다. 선택 과목명이 필수가 아니라는 검증은 입력 모델·추출 계약을 도입할 때 추가한다.

RED 실행 후 테스트별 실패 원인을 보고하고 `test: define assignment input validation` 커밋 명령을 안내한 뒤 멈춘다. 사용자가 테스트를 커밋하고 GREEN 진행을 확인하기 전에는 구현하지 않는다.

## 8. 실제 ChatKHU 검증 단계

Mock 기반 도메인·호출 흐름 검증이 끝난 뒤 수행한다. CI나 일반 pytest와 분리한다. 현재는 실호출하지 않는다.

선행 조건:

- 실제 API 주소, model ID, 인증·요청·응답 형식과 이용 가능 여부 확인.
- 키를 안전한 실행 환경에서 제공. 보고서·fixture·로그에 키를 넣지 않음.
- 사용 가능한 실제 공지 3~5개 확보. 없는 공지를 실제 사례로 꾸미지 않음.
- 사례별 사람이 확인한 기대 항목과 불확실한 정보를 구분.

사례에는 가능하면 명시적 마감·과목명, 과목명 누락, 연도 누락, 여러 날짜·목록 요구사항을 포함한다. 실제 확보하지 못한 유형은 미확보라고 기록한다.

실행 기록에는 사례 ID, 서울 기준 실행 시각, 대상 commit, 확인된 model·설정, 원문 또는 안전하게 보관한 원문 참조, 추출값·근거, 제외·미확정 항목, 사람이 확인한 차이, 실제 지연·오류를 남긴다. 분석 전후 운영 통계 차이로 호출·실패·검증 제외·Fallback을 기록한다. 검토 전 과제가 저장되지 않는지도 확인한다.

문제를 발견해 수정하기로 하면 실제 응답에서 비밀·불필요한 개인정보를 제거한 fixture로 재현하고 RED → 사용자 test commit → GREEN 확인 → 수정 → 전체 테스트 → 사용자 fix commit을 수행한다. 같은 원문·가능한 같은 모델 설정으로 재실행하고 개선 전후와 새 통계 차이를 비교한다. 확률적 출력 변동과 코드 개선을 혼동하지 않는다.

실제 오류가 없으면 문제 미발견으로 기록한다. 연결 불가·키 없음이면 실호출 검증은 미완료다. 별도로 키 제거·가짜 전송 실패를 이용한 Fallback 동작을 실제 로컬 서비스에서 확인하되, 의도적으로 만든 장애와 실제 제공자 장애를 구분한다.

## 9. CI/CD와 실제 배포 차단 증명

실제 배포 대상은 HW3 확인 후 확정한다. 서로 다른 검증용 파이프라인의 skip만으로 실제 배포가 막혔다고 주장하지 않는다.

정상 워크플로:

1. PR에서 GitHub-hosted Runner가 비밀 없이 pytest를 수행한다.
2. main 병합 후 같은 워크플로가 test를 수행한다.
3. `build`는 `needs: test`로 연결하고 성공 시에만 Docker Hub에 commit 기반 이미지와 digest를 남긴다.
4. `deploy`는 `needs: build`로 연결하고 신뢰할 수 있는 main 코드만 Self-hosted Runner에서 실행한다.
5. Health의 DB·스키마·SHA를 확인하고 실패 시 이전 정상 버전으로 복구한다.

배포 단계에는 동시 실행 제한, 최소 권한, 고정된 외부 action 참조, 안전한 비밀 전달을 적용한다. PR의 untrusted 코드를 Self-hosted Runner에서 실행하지 않는다. main 보호 설정의 실제 지원·권한은 확인한다.

안전한 실패 증명 절차:

1. 정상 배포 후 현재 정상 SHA·이미지·데이터를 기록한다.
2. 실제 배포용 main 워크플로를 명시적 검증 입력으로 실행한다. build·deploy의 브랜치·이벤트 조건은 참이어야 한다.
3. 해당 실행의 test 단계에서만 결정적으로 실패하는 검증 테스트를 수집한다. 일반 실행에 영구 실패를 남기지 않는다.
4. pytest를 실제 실패 상태로 끝내고 실패를 성공으로 감싸지 않는다.
5. 실제 build·deploy job이 needs 실패 때문에 skipped가 된 실행 그래프·로그·run URL을 확보한다. 검증 입력 자체로 build·deploy를 skip시키는 조건을 넣지 않는다.
6. 새 이미지 push·배포가 없고 실행 중인 정상 SHA·데이터가 그대로임을 확인한다.
7. 정상 입력의 후속 실행으로 같은 build·deploy 경로가 성공하는 증거를 확보한다.

이 절차는 승인된 배포 검증 단계에서만 수행한다. 기존 HW3 운영 서비스를 고의로 실패시키지 않는다. 초기 설정 단계에서는 워크플로를 만들거나 실행하지 않는다.

추가 검증:

- 새 DEADLINE 전용 Volume에서 과제를 등록하고 이미지 교체 후 같은 과제를 확인한다.
- Health 실패·SHA 불일치 복구는 먼저 기존 서비스와 분리된 새 DEADLINE 검증 대상으로 수행한다.
- 이전 정상 digest·설정 복구 및 복구 후 Health를 확인한다.
- DB는 호환 가능한 변경만 자동화한다. 복구 시 Volume 삭제나 검증 없는 DB 덮어쓰기를 하지 않는다.
- 최초 배포에 이전 이미지가 없거나 복구 자체가 실패하면 그 상태를 명시한다.

## 10. 서브에이전트 리뷰와 수정

구현 후 정확성, 보안, 배포 안정성의 세 관점에서 독립적으로 리뷰한다. 초기 설정 중에는 리뷰 에이전트를 실행하지 않는다.

| 관점 | 중점 |
|---|---|
| 정확성 | 시간 경계, 진행률, 정렬, 선택 과목명, 근거 검증, 재시도·통계 |
| 보안 | 키·로그·이미지, 텍스트 표시, SQL, Origin·Host, 공개 포트, PR/Runner 경계 |
| 배포 안정성 | needs, 실제 차단 증명, Volume, 권한, commit SHA, 동시 배포, rollback, DB 호환 |

모든 발견 사항은 실제 파일·행 번호, 재현 가능한 입력·절차, 기대/실제 결과, 확인 상태, 수정 방안을 포함한다. 추측은 미확인으로 표시한다. 채택한 결함은 별도 RED와 test commit부터 처리한다. 수정 후 재현 테스트와 전체 테스트를 실행하고 실제 수정 커밋을 리뷰 기록에 연결한다.

## 11. 제출물과 증빙 확보

| 제출물 | 확보 방법·완료 조건 | 현재 상태 |
|---|---|---|
| GitHub Repository 링크 | DEADLINE 저장소 생성·remote 확인 후 README에 실제 링크 | 미정 |
| README.md | 의존성·설정·실행·테스트·접근 제한·배포 절차 | 초기 개요 작성 |
| 다른 사용자의 실행 검증 | 타인이 깨끗한 환경에서 README를 따라 실행. OS·Python·commit·명령·결과·문제와 수정 기록 | 미실시 |
| AGENTS.md | 한국어 규칙과 실제 준수 기록 | 초기 초안 작성 |
| 개발 전 설계·계획 | design.md·plan.md를 구현 전 초기 커밋에 포함 | 작성, 사용자 커밋 대기 |
| TDD 커밋 이력 | RED 로그·test SHA·GREEN 로그·feat/fix SHA 연결 | 미시작 |
| 실제 LLM 실행 | 실제 공지 3~5건, 원문 비교, 실측 통계, 발견 사항과 개선 전후 | 미실시 |
| Fallback 검증 | 키 없음·실패 경로의 동작과 통계, 의도적 장애 명시 | 미실시 |
| 배포 차단 스크린샷 | 실제 main 배포 워크플로의 test 실패와 needs로 막힌 build·deploy | 미실시 |
| 배포 성공 스크린샷 | 성공 그래프, 이미지 식별자, Health의 실제 SHA | 미실시 |
| 실행 중 서비스 스크린샷 | 과목명·상태·D-day·진행률·검토 화면·통계 | 미실시 |
| 서브에이전트 리뷰·수정 커밋 | 세 관점 보고, 채택·보류 이유, 회귀 테스트·fix SHA | 미실시 |
| 병합된 PR 링크 | 실제 리뷰·체크·병합 상태가 있는 기능 PR | 미정 |
| 2페이지 보고서 | 아래 구성으로 정확히 2페이지인지 렌더링 확인 | 미작성 |
| StudentID_Name_HW6.zip | 실제 학번·이름 확인 후 아래 제출 파일을 묶고 재검사 | 미작성 |

증거는 `docs/evidence/`, 리뷰는 `docs/reviews/`에 정리한다. CI run URL·PR URL·commit SHA를 연결하고 비밀이 없는 화면만 사용한다. 원문과 응답의 공유 가능 범위를 확인하고 민감한 원문을 무조건 공개 저장소에 넣지 않는다.

2페이지 보고서 구성:

- 1페이지: 서비스 개요, 선택 과목명, 핵심 규칙과 테스트·경계 표, TDD 이력 참조.
- 2페이지: LLM 근거 검증·Fallback·실측 결과, 세 리뷰의 실제 발견/수정 결과, 배포 차단·성공 증거 참조.
- 발견 사항이 없거나 검증하지 못한 경우 그대로 기록한다. 페이지 수와 가독성을 실제 렌더링으로 확인한다.

ZIP에는 소스·테스트·문서·안전한 설정 예제·보고서·증거 참조를 포함한다. `.venv`, `.git`, 실제 `.env`, 키, 개인 DB, Runner, 불필요한 캐시를 제외한다. 압축 해제 후 README 재현과 파일 목록을 확인한다. 학번·이름은 과거 폴더명에서 임의 추정하지 않는다.

## 12. 미확인 사항과 진행 조건

- 새 GitHub 저장소 URL·권한·기본 브랜치·보호 설정·Secrets·Docker Hub 대상.
- ChatKHU 주소·model·실제 요청/응답 형식·키 제공·실제 공지 확보.
- Docker 엔진과 Runner 온라인 상태, 기존 배포 대상의 포트·Volume·방화벽·권한.
- 기존 HW3 Git 상태와 원격 접근. 기존 설정의 Health·rollback 실제 동작.
- CI·이미지의 Python 버전과 새 `.venv` 런타임 의존성 호환성.
- Windows 파일 권한, DB 잠금·경합, Volume 쓰기 권한, 백업 경로.
- 다른 사용자의 실행 결과, 실제 API 결과, 배포 차단·성공·복구 결과.
- 실제 제출 학번·이름과 제출 형식의 추가 지침.

지금은 초기 설정 검토와 사용자 초기 커밋 완료를 기다린다. 미확인 환경을 사용 가능으로 가정해 배포나 실호출을 진행하지 않는다.
