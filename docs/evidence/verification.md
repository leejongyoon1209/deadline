# 로컬 MVP 검증 및 제출 현황

## 최신 Docker·제출 검증

실제 이미지 빌드·비루트 실행·교체 영속성·격리 Health 실패 rollback을 완료했다. Windows 82 passed, Linux 테스트 이미지 82 passed를 확인했다. 연결 설정을 비운 컨테이너의 예시 3건은 calls=0, fallbacks=3이며 실제 LLM 실호출은 미실시다. 자세한 결과는 [Docker 기록](docker-validation.md)과 docker-validation.json, fallback-docker.json에 있다.

## 첫 로컬 MVP 검증 기록(이전 단계)

- 전체 pytest: 82 passed, 오류·skip·xfail 0. Starlette/AnyIO deprecation warning 1건.
- 최종 외부 네트워크 차단 재실행: 82 passed, 외부 접근 시도 0건, 임시 SQLite 연결 58회. 실제 서비스 data/ DB 접근도 금지한 상태로 통과했다.
- 최초 34건 테스트 파일은 초기 RED 커밋 b3229c8과 diff가 없다.
- 순수 규칙, 가짜 provider, httpx MockTransport, 임시 SQLite, in-process API로 테스트했다.
- 127.0.0.1:8016에서 실제 Uvicorn·SQLite 서비스 실행을 확인했다.
- 브라우저에서 예시 공지→Fallback→제목 수정→등록, 체크리스트 50%, 제출 완료, 다른 과제 직접 등록을 실제 수행했다.
- 수정 버전 109415b로 프로세스를 재시작한 뒤 과제 2건과 진행률 0/50%가 유지됨을 HTTP 조회로 확인했다. Docker Volume 검증과는 별개다.
- 실제 통계는 analyses=1, calls=0, failures=0, excluded=0, fallbacks=1이었다. 화면 확인용 재분석 시 이후 누적값은 증가할 수 있다.
- 수정 후 브라우저에서 과제 수정 저장과 재분석 취소도 확인했다. 과제는 2건을 유지하고 통계는 analyses=2, fallbacks=2가 됐다. 나머지 카운터는 0이다.
- screenshot dashboard.jpg와 review-screen.jpg는 실제 브라우저 화면이다. 예시는 기능 검증용으로 작성했으며 실제 교수 공지·실제 LLM 결과로 주장하지 않는다.
- dashboard.jpg는 첫 등록 흐름 시점(Fallback 1)의 실제 화면을 보존했다. 최신 검토 화면은 근거 수정 후 다시 캡처했다. 마지막 전체 화면 재캡처는 도구 오류로 실패했으며 새 성공 화면을 만들지 않았다. 최종 브라우저 console error 기록은 빈 목록이었다.
- Compose config --quiet 통과. 실제 Engine 연결 실패로 컨테이너 검증은 미실시다.

## 핵심 규칙과 테스트

| 핵심 규칙 | 테스트 |
|---|---|
| 빈 제목·날짜·윤년·서울→UTC | test_title_validation.py, test_deadline_validation.py |
| 완료 우선·기한 초과·72시간·D-day | test_scheduling.py |
| 마감 정렬·빈/전체/부분 체크 진행률 | test_scheduling.py |
| 원문 근거·미확정 연도·중복·재시도·Fallback | test_extraction.py |
| 영속성·CRUD·검토 후 등록·통계·Health·Origin | test_service.py |
| 화면 진입·정적 자산·CSP | test_dashboard.py |
| 배포 실패·초기 배포·복구 | test_rollout.py |
| 실제 build/deploy needs·비밀 분리 | test_pipeline.py |
| 리뷰 결함·근거·제공사 옵션 | test_review_regressions.py |

TDD의 실제 단계별 결과·커밋 SHA는 tdd.md에 있다. 초기 인터페이스 준비는 별도 chore, 테스트는 test, 구현은 feat/fix로 분리했다. 단순 누락 파일 RED(화면·workflow)와 업무 함수 미구현 RED를 구분해 기록한다.

## 실제 LLM 확인 상태

공개 제공사 문서의 base URL과 OpenAI 호환 계약은 확인했다. KHU 경로가 현재 일반 Gateway 문서로 이동하므로 사용자의 학교 계정 적용·크레딧·model 권한은 별도 확인해야 한다. 실제 키·model 설정이 없어 실호출은 0건이며 실제 공지 3~5건 검증은 미실시다.

키·설정 확인 후 3~5개의 비민감 실제 공지를 같은 로컬 화면에서 분석하고 원문/추출/제외/미확정 항목, 실행 SHA·model, 통계 전후 차이를 기록한다. 문제 채택 시 가짜 응답 fixture로 RED→test commit→수정→GREEN→fix commit 후 같은 원문을 재실행한다. 발견하지 않은 오류와 가짜 개선 결과를 만들지 않는다.

## 평가 여섯 항목

| 항목 | 로컬 충족 | 남은 외부 증거 |
|---|---|---|
| Product | CRUD·분석 검토·대시보드·README·실제 화면 | 다른 사용자의 README 실행 |
| TDD | 3개 이상 핵심 규칙 RED/test/GREEN/feat 이력, Mock | 원격에서도 동일 이력 확인 |
| LLM | 실제 호출 코드·검증·Fallback·실측 로컬 통계 | 실제 학교 키·model·공지 3~5건 |
| DevOps | 실제 로컬 Docker 빌드·Health·Volume 교체·rollback, CI DAG | Runner·Docker Hub·실제 Actions 차단/성공 화면 |
| Agent | AGENTS·사전 설계·세 실제 리뷰·회귀와 fix | 없음(각 리뷰 검증 한계는 별도 명시) |
| GitHub | feature branch와 로컬 커밋 | 저장소 URL·push·PR 리뷰·main 병합 |

## 제출 확인표

준비: 소스·테스트·README·AGENTS·사전 설계/계획·TDD 기록·로컬 화면·리뷰/수정 이력·2페이지 보고서.

미확보: 실제 Repository/병합 PR 링크, 다른 사람의 실행 기록, 실제 ChatKHU 공지 비교, 원격 배포 차단/성공 화면이다. 로컬 Docker 데이터 유지·실제 복구는 추가 확인했다.

ZIP은 StudentID_Name_HW6.zip 초안으로 만들고 실제 학번·이름은 사용자 확인 후 확정한다. 비밀·.env·DB·.venv·.git·Runner·캐시·artifacts를 제외하고 압축 목록을 검사한다. 이 초안을 외부 증빙이 모두 채워진 최종 제출물이라고 주장하지 않는다.

72c1077 스냅샷의 ZIP을 새 임시 디렉터리에 풀어 실제로 전체 82 passed(1.83초)를 확인했다. 압축 엔트리 71개(추적 파일 69개와 실제 이력/제출 설명 2개), 무결성 정상, 금지 경로 0개였다. 같은 개발 가상환경을 사용한 로컬 재현이므로 타인의 깨끗한 환경 실행으로 주장하지 않는다. 이 기록 추가 후 ZIP을 다시 생성한다.

이번 검증에서는 기존 기능·테스트를 수정하지 않았다. 기존 TDD/리뷰 이력은 그대로 유지한다. 외부 설정과 실제 배포 증거 절차는 docs/external-setup.md에 있다.
