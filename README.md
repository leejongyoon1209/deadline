# DEADLINE

공지사항을 검토 가능한 과제 후보로 바꾸는 개인용 과제·일정 관리 MVP다. **실제 작동하는 로컬 서비스**를 구현했다. 과목명, 마감·D-day·진행률, 제출 완료와 운영 통계를 한 대시보드에서 관리한다.

![실제 로컬 실행 화면](docs/evidence/dashboard.jpg)

화면의 두 과제는 기능 검증용 비민감 예시다. 실제 교수 공지나 실제 LLM 성공 사례가 아니다.

## 빠른 실행

확인 환경: Windows / Python 3.13.5. 새 가상환경에서 설치한다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8016
```

[로컬 대시보드](http://127.0.0.1:8016)와 [Health](http://127.0.0.1:8016/health)를 연다. 다른 포트를 사용하려면 `--port`를 바꾼다. Linux/macOS에서는 `.venv/bin/python`을 사용하되 별도 사람의 재현 검증은 아직 미실시다. 로컬 가상환경 재생성·설치 검증과 타인의 실행은 구분한다.

기본 DB는 `data/deadline.sqlite3`다. `DATABASE_PATH` 환경 변수로 변경할 수 있다. `.env`를 로컬 앱이 자동으로 읽지는 않는다. 운영 설정은 프로세스 환경 변수로 주입한다. Compose는 `.env`의 치환 값을 사용할 수 있다. 환경 변수 `DEPLOYED_COMMIT`이 없으면 Health는 `local-unverified`로 표시한다.

## 사용 흐름

1. 공지를 붙여 넣거나 예시 입력을 누른다.
2. 분석 결과의 원문·근거와 날짜를 확인하고 수정한다. 과목명은 선택이다.
3. 확인하고 등록을 누른 뒤에만 과제가 저장된다. 직접 등록도 가능하다.
4. 체크리스트·진행률·제출 완료를 관리하고 과제를 수정·삭제한다.
5. LLM 운영 통계에서 호출·실패·검증 제외·Fallback을 확인한다.

Fallback의 첫 줄 제목 등은 후보이므로 반드시 확인한다. 연도·마감이 불확실하면 직접 입력한다. 여러 날짜 또는 지원하지 않는 명시적 시간대는 자동 확정하지 않는다. 삭제에는 복원 기능이 없으므로 개인 데이터를 주의해서 관리한다.

## 핵심 규칙

| 항목 | 동작 |
|---|---|
| 제목 | 앞뒤 공백 제거, 빈 값 거부 |
| 날짜·시각 | YYYY-MM-DD / HH:MM / HH:MM:SS, 실제 달력 검증 |
| 날짜만 입력 | 서울 당일 23:59:59.999999까지 |
| 기한 초과 | 현재 시각이 마감 시각보다 클 때 |
| 마감 임박 | 미완료이며 남은 시간 0~72시간, 양 끝 포함 |
| 완료 | 제출 완료 표시가 우선, 체크리스트 100%와 별개 |
| D-day | 서울 달력 날짜 차이 |
| 정렬 | 미완료 먼저, 마감·ID 순 |
| 진행률 | 완료/전체, 빈 목록 0%, 표시 정수 버림 |

## LLM과 Fallback

필수 설정은 `FACTCHAT_API_KEY`, `CHATKHU_BASE_URL`, `CHATKHU_MODEL`이다. 키·모델이 없으면 Fallback으로 실행 가능하다. 키를 채팅·코드·커밋에 넣지 않는다.

제공사 공개 문서에서 OpenAI 호환 base URL `https://factchat-cloud.mindlogic.ai/v1/gateway`와 Chat Completions 형식을 확인했다. 사용자 학교 계정에 적용되는 키와 사용 가능한 model ID는 아직 확인하지 못했다. [제공사 개요](https://docs.mindlogic.ai/docs/khu/api-gateway/getting-started/overview), [API 계약](https://docs.mindlogic.ai/docs/general/api-gateway/reference/chat-completions), [모델 확인](https://docs.mindlogic.ai/docs/general/api-gateway/getting-started/models)을 참고한다. 임의의 기본 model을 설정하지 않는다.

LLM 응답의 JSON·필드·원문 인용·값·날짜를 Python으로 검증한다. 중복 요구사항은 제거한다. JSON 구문 오류만 한 번 재시도하며 호출 실패 시 Fallback을 사용한다. 시간대 변환·상태·진행률은 Python이 계산한다. 실제 키 미설정으로 실호출 3~5건 비교는 미실시다. 검증 방법과 남은 증거는 [실행 기록](docs/evidence/verification.md)에 있다.

## 테스트와 TDD

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

82개 테스트 통과를 확인했다. 기존 첫 34개 테스트는 변경하지 않았다. 테스트는 가짜 provider·httpx MockTransport·임시 SQLite·프로세스 내부 TestClient를 사용한다. 실제 LLM과 외부 네트워크를 호출하지 않는다. Starlette/AnyIO의 비차단 deprecation warning 1건이 있으며 현재 의존성을 고정했다.

[실제 RED/GREEN·커밋 대응](docs/evidence/tdd.md), [규칙·테스트 표](docs/evidence/verification.md), [실제 리뷰](docs/reviews/results.md)를 참고한다. 테스트와 구현은 별도 커밋이며 review 회귀 테스트도 수정 전에 커밋했다.

## Docker와 접근 제한

```powershell
docker compose up -d --build
docker compose ps
```

기본 Compose 접속 주소는 [127.0.0.1:8000](http://127.0.0.1:8000)이다. 로컬 Uvicorn과 포트가 다르다. Compose 이름을 명시해 한글 폴더에서도 구성 검사를 통과했다. `deadline-hw6-data` Volume이 DB를 보관한다. `docker compose down -v`는 데이터를 삭제하므로 재배포 절차에서 사용하지 않는다.

실제 Docker 빌드·컨테이너 실행·교체 후 Volume 데이터 유지·격리된 unhealthy 후보의 이전 컨테이너 복구를 검증했다. 현재 검증 서비스는 [127.0.0.1:18860](http://127.0.0.1:18860)에서 실행 중이다. Windows와 Linux 테스트 컨테이너 모두 82개 테스트가 통과했다. [실제 Docker 기록](docs/evidence/docker-validation.md)을 참고한다. Docker Hub·GitHub 원격 배포는 아직 미검증이다. 기존 HW3 Runner는 다른 저장소에 등록되어 있으며 현재 로컬 서비스/프로세스가 조회되지 않았다.

서비스에는 로그인 기능이 없다. 호스트 게시 주소를 loopback으로 제한하고 원격 개인 접속은 SSH 터널 또는 통제된 VPN을 사용한다. 공개 인터넷에 무인증으로 노출하지 않는다. 사용자 텍스트는 DOM textContent로 표시하고 SQL 값은 매개변수화한다. 변경 요청의 Origin과 JSON 형식을 검사한다.

## GitHub와 배포

현재 feature branch는 `feat/assignment-validation`이다. 원격 저장소 생성·push·PR·병합은 수행하지 않았다. 저장소와 PR 링크는 승인 후 실제 값으로 추가한다.

workflow는 PR의 test와 main의 test→build→deploy를 구성한다. test 실패는 needs로 실제 build/deploy를 막는다. 배포는 Windows Self-hosted Runner용이며 API 키는 deploy에만 전달한다. main 병합 후 정상 배포를 수행한다. 실제 차단·성공 화면은 아직 없으며 브랜치 조건만으로 skip된 화면을 증거로 사용하지 않는다.

## 문서와 제출

- [AGENTS](AGENTS.md), [개발 전 설계](docs/design.md), [자율 개발 계획](docs/plan.md)
- [실행 검증 및 남은 작업](docs/evidence/verification.md), [배포](docs/deployment.md), [사용자 외부 설정 명령](docs/external-setup.md)
- [2페이지 보고서](output/pdf/HW6_report.pdf)

다른 사용자의 README 실행, 실제 LLM, Docker Hub·원격 CI/CD, Repository·병합 PR 링크는 외부 확인이 남았다. 로컬 Docker 실검증은 완료했다. 제출 ZIP은 실제 학번·이름을 확인한 후 파일명을 확정해야 한다. .env·키·개인 DB·.git·.venv·Runner·캐시는 제출하지 않는다.
