# 최종 실제 실행 검증 기록

확인일: 2026-12-06, Asia/Seoul. 기능 코드·테스트·운영 DB·통계·Docker 리소스·Runner 설정을 변경하지 않았다. 추가 LLM 요청, 원격 push, workflow 재실행도 하지 않았다. 보고서와 ZIP은 생성·갱신하지 않았다.

## 저장소·PR·Actions

- [Repository](https://github.com/leejongyoon1209/deadline)의 원격 main은 `9ed791391751a96bf9a43728cf2b46df6b613cdc`다. `git fetch origin main`으로 확인했다.
- [PR #1](https://github.com/leejongyoon1209/deadline/pull/1)은 `eba5610`, [PR #2](https://github.com/leejongyoon1209/deadline/pull/2)는 `9ed7913`으로 병합됐다. GitHub API에서 두 PR의 `merged=true`를 확인했다.
- 저장소 visibility는 확인 시점 **Private**다. 링크만으로 비로그인 사용자가 접근할 수 있다고 가정하지 않는다. 평가자의 접근 권한 또는 공개 전환 여부는 사용자가 결정하며 이번 작업에서는 변경하지 않았다.
- 최종 문서 브랜치는 원격 main에서 만든 `codex/docs-final-verification`이다. 기존 커밋을 삭제·재작성하지 않았다.

GitHub API의 run/job/step 결과와 로그를 확인했다. 아래 세 실행의 SHA와 workflow는 동일하다.

| 실행 | 이벤트 | test | build | deploy | 로그 확인 |
|---|---|---|---|---|---|
| [#5 성공](https://github.com/leejongyoon1209/deadline/actions/runs/47628875599) | push, main | success | success | success | 83 passed, warning 1, 0.56초 |
| [#6 차단](https://github.com/leejongyoon1209/deadline/actions/runs/47629732196) | workflow_dispatch, main | failure | skipped | skipped | `GATE_FAILURE: true`, `Intentional CI gate proof`, 1 failed + 83 passed |
| [#7 정상 재실행](https://github.com/leejongyoon1209/deadline/actions/runs/47630007832) | workflow_dispatch, main | success | success | success | deploy의 status=ok, commit=`9ed7913…` |

[#6 test 로그](https://github.com/leejongyoon1209/deadline/actions/runs/47629732196/job/146019262836)의 실패는 의도적으로 생성한 임시 테스트의 assertion이다. build/deploy의 main·이벤트 조건은 참이고 `needs`로 차단됐다. 브랜치 조건에 따른 skip 증거가 아니다. 소스 브랜치에는 이 임시 실패 테스트가 남지 않는다. [workflow](../../.github/workflows/deploy.yml)의 test→build→deploy 의존성과 gate_failure는 유지됐다.

사용자가 제공한 실제 캡처를 원본 변경 없이 복사했다: [성공 화면](actions-success.png), [차단 화면](actions-blocked.png). 새로 촬영한 [실제 배포 서비스 화면](deployed-service.jpg)은 현재 과제 3건과 통계를 보여준다. 화면의 공지는 사용자가 만든 테스트용 자료다.

## 배포 Health·환경

2026-12-06 17:56 KST의 읽기 전용 HTTP 조회:

```json
{"status":"ok","database":"ok","schema":1,"commit":"9ed791391751a96bf9a43728cf2b46df6b613cdc"}
```

- 서비스: `http://127.0.0.1:8000`, `/health`, `/api/statistics`.
- 컨테이너 `deadline-hw6`: healthy, 사용자 `10001:10001`, 게시 `127.0.0.1:8000`.
- 이미지 `leejongyoon1209/deadline:9ed791391751a96bf9a43728cf2b46df6b613cdc`와 컨테이너 commit label, Health SHA가 일치한다.
- Volume `deadline-hw6-data`가 `/data`에 연결됐다. 기존 로컬의 교체 영속성·격리 rollback 실험은 [Docker 기록](docker-validation.md)에 있으며 이번 작업에서 고의 장애나 추가 배포를 실행한 것은 아니다.
- 실제 배포 Runner에서 기존 Python/Docker 사전 점검이 성공한 것은 #5·#7 job step 결과로 확인했다. [Windows Python 수정](windows-deploy-python.md)의 RED `248dbfe` → fix `0249333` 이력도 main에 포함돼 있다.

## 실제 LLM 검증

실행자는 사용자이며 이번 에이전트 작업은 이후 상태를 읽기 전용으로 대조했다. 모델 설정은 `gpt-6.2-sol`, base URL은 `https://factchat-cloud.mindlogic.ai/v1/gateway`다. 키 존재만 확인했고 값은 출력·기록하지 않았다.

`/api/statistics`와 SQLite `analysis_runs`의 합계를 대조했다:

| 분석 ID | source | calls | failures | excluded | fallbacks |
|---|---|---:|---:|---:|---:|
| 1 | llm | 1 | 0 | 1 | 0 |
| 2 | llm | 1 | 0 | 0 | 0 |
| 3 | llm | 1 | 0 | 0 | 0 |
| 누적 | | **3** | **0** | **1** | **0** |

analyses=3, provider_configured=true다. 첫 분석 직후 통계는 사용자가 제공했고 현재 저장된 분석 1번 카운터도 일치한다. 이 수치는 이번 조회 전후 변함이 없는지 재확인했다. 모델의 개별 원본 응답은 저장돼 있지 않으므로 추출 정확도 100%를 주장하지 않는다.

사용자 제공 공지 원문과 운영 DB `tasks.source_notice`·최종 저장 결과를 대조했다. 아래 날짜·시각 표시는 서울 기준이다.

| 공지·과제명 | 과목 | 원문 마감 | 실제 저장 마감 | 체크리스트 |
|---|---|---|---|---:|
| HW6 최종 과제 제출 안내 | 오픈소스 SW 개발 방법 및 도구 | 2026년 12월 9일 오후 11시 59분 | 2026-12-09 23:59:59.999999, `due_kind=date` | 7 |
| 개인 프로젝트 최종 제출 안내 | 빅데이터 프로그래밍 | 2026-12-18 23:59:59 | 2026-12-18 23:59:59, `due_kind=datetime` | 4 |
| 졸업프로젝트 최종 평가 준비 | 졸업프로젝트 | 2026-12-16 15:00 | 2026-12-16 15:00:00, `due_kind=datetime` | 4 |

UTC 저장값은 각각 `2026-12-09T14:59:59.999999+00:00`, `2026-12-18T14:59:59.000000+00:00`, `2026-12-16T06:00:00.000000+00:00`다. 제출 방법도 각각 원문의 e-campus ZIP 업로드, e-campus, 지도교수 이메일과 일치했다. 이는 최종 등록 데이터 비교이며 사용자 검토 중 수정 여부까지 복원한 결과는 아니다.

### 제외 1항목과 시각 유실의 확인 한계

첫 공지의 정확한 마감 시각이 최종 등록에서 보존되지 않은 것은 확인했다. 날짜 전용 입력의 종료 시각 처리 규칙 자체와 별개로, 이 공지 결과에는 원문의 `23:59:00`이 보존되지 않았다. 현재 알려진 정확성 한계로 기록하고 등록 전 시각 검토가 필요하다. 이번 최종 정리에서는 기능을 수정하거나 DB 값을 보정하지 않았다.

운영 DB를 `file:/data/deadline.sqlite3?mode=ro`와 `PRAGMA query_only=ON`으로 열어 실제 테이블과 컬럼을 조사했다. 테이블은 tasks, checklist_items, analysis_runs다. `tasks`에는 source_notice만 있고 **source metadata·원본 모델 응답·필드별 제외 사유·분석 ID 연결 컬럼은 없다**. analysis_runs에는 source와 합계 카운터만 있다. 따라서 제외 1항목이 due_time이었는지, 원문 근거·형식·중복 중 어느 이유였는지 확정할 수 없다.

[검증 함수](../../app/domain/extraction.py)는 값과 근거의 원문 일치를 요구하지만, 코드의 일반 동작만으로 해당 실행의 누락 원인을 확정하지 않는다. 재호출은 원래 응답을 복구하지 못하고 통계도 바꾸므로 수행하지 않았다. 개선 전후 실험도 이번에는 없으며 가짜 개선 결과를 기록하지 않는다.

### 검증·Fallback 증거

[Mock 테스트](../../tests/unit/test_extraction.py)는 원문 근거 없는 값·연도 미확정·잘못된 날짜·중복 제거·JSON 1회 재시도·호출 실패 Fallback을 검증한다. `httpx.MockTransport`로 실제 외부 통신을 대체한다.

실제 키 없는 별도 Docker 검증의 [기록](fallback-docker.json)은 공지 3건, calls=0, failures=0, fallbacks=3이다. 이번 키가 설정된 운영 환경의 Fallback=0과 혼동하지 않는다. 운영 키를 제거하거나 통계를 초기화하지 않았다.

## 테스트·TDD·리뷰 보존

이번 실행: `.\.venv\Scripts\python.exe -m pytest -q` → **83 passed, warning 1, 2.29초**, 실패·오류·skip 0. 경고는 기존 Starlette/AnyIO BlockingPortal alias deprecation이다. 기능·테스트 파일은 변경하지 않았다.

| 규칙 | 실제 테스트와 경계 |
|---|---|
| 빈 제목 거부·공백 정리 | [title tests](../../tests/unit/test_title_validation.py): 정상 유지, 양끝 공백 제거, 빈 값·공백·줄바꿈 거부 |
| 유효한 날짜·시각 | [deadline tests](../../tests/unit/test_deadline_validation.py): 고정 형식, 윤년/비윤년, 13월·4/31, 잘못된 시각, 날짜 종료, 분/초 정밀도, 서울→UTC |
| 기한 초과 | [status tests](../../tests/unit/test_scheduling.py): 마감 1μs 이후 overdue, 정확히 마감 urgent |
| 3일 이내 마감 임박 | 같은 파일: 남은 0·72시간 포함, 72시간+1μs active |
| 미완료 마감순 정렬 | 같은 파일: 미완료 먼저, 마감 동률 ID순, 완료 뒤, 입력 불변·빈 목록 |
| 부분 체크 진행률 | 같은 파일: 1/4=25%, 1/3=33% |
| 빈 체크리스트 | 같은 파일: 0% |
| 모두 체크 | 같은 파일: 100%, 자동 제출 완료와는 별개 |
| 제출 완료 우선 | 같은 파일: 과거·미래 마감 모두 completed |
| D-day | 같은 파일: 어제·오늘·내일, 서울 자정 경계, aware now 요구 |

세 가지 이상의 독립 핵심 규칙에 테스트 우선 이력이 있다. 제목·날짜는 `b3229c8` → `6e6147b`, 상태·D-day·정렬·진행률은 `01e37e2` → `0dd33d3`, 추출은 `2ecbf56` → `20bbd0e`다. [TDD 표](tdd.md)와 각 커밋의 파일 범위를 확인했다. 최초 34개 테스트는 `b3229c8`과 현재 main 사이 diff가 없다.

초기 [AGENTS](https://github.com/leejongyoon1209/deadline/blob/4d66a32/AGENTS.md)·[설계](https://github.com/leejongyoon1209/deadline/blob/4d66a32/docs/design.md)·[계획](https://github.com/leejongyoon1209/deadline/blob/4d66a32/docs/plan.md)이 기능 구현 이전 커밋에 있고 현재 파일과 역사도 유지됐다. [실제 세 리뷰](../reviews/results.md), 회귀 RED [6289386](https://github.com/leejongyoon1209/deadline/commit/6289386), 수정 [109415b](https://github.com/leejongyoon1209/deadline/commit/109415b)도 원격 main 이력에 있다. 개별 리뷰의 재현 한계와 확인 여부는 그대로 유지했다.

## 여섯 평가 기준과 실제 링크

평가 문구는 사용자가 제공한 `HW6_tutorial_v0.3.pdf` 4페이지 표와 38페이지 요구사항을 기준으로 한다. PDF 원본 자체를 열람한 것은 아니다. 아래는 실행 증빙 목록이며 사용자 보고서를 대신하지 않는다.

| Area | 요구사항에 대응하는 실제 증거 | 상태·한계 |
|---|---|---|
| Product | [README](../../README.md), [실제 서비스 화면](deployed-service.jpg), 위 Health·과제 3건 확인 | 작동·실행 안내 확인. 별도 다른 사람의 깨끗한 환경 README 실행은 미확인 |
| TDD | [커밋 이력](https://github.com/leejongyoon1209/deadline/commits/main/), [TDD](tdd.md), [Mock tests](../../tests/unit/test_extraction.py) | 3개 이상 핵심 규칙 테스트 우선, 테스트·구현 커밋 분리 |
| LLM | 위 실제 3회 호출·DB 비교, [검증/Fallback tests](../../tests/unit/test_extraction.py), [키 없는 실행](fallback-docker.json) | 실제 호출·검증·Fallback 확인. 첫 공지 시각 유실과 제외 원인 미확인 명시 |
| DevOps | [blocked #6](https://github.com/leejongyoon1209/deadline/actions/runs/47629732196), [success #5](https://github.com/leejongyoon1209/deadline/actions/runs/47628875599), [workflow](../../.github/workflows/deploy.yml), [보안 점검](../publication-audit.md) | 동일 SHA·게이트, Docker 자동 배포와 차단 확인. 비밀 리터럴 미발견은 점검 범위 내 결론 |
| Agent | [AGENTS](../../AGENTS.md), [사전 설계](../design.md), [계획](../plan.md), [리뷰](../reviews/results.md), [fix](https://github.com/leejongyoon1209/deadline/commit/109415b) | 규칙·계획·실제 리뷰와 채택 수정 이력 유지 |
| GitHub | [PR #1](https://github.com/leejongyoon1209/deadline/pull/1), [PR #2](https://github.com/leejongyoon1209/deadline/pull/2) | feature branch → PR → main 병합 확인 |

38페이지의 Repository와 세 종류 화면은 위 링크로 대응한다. 2페이지 보고서는 사용자가 직접 작성한다. 보고서·제출 ZIP은 이번 작업에서 만들거나 갱신하지 않았다. 현재 Private인 저장소의 평가자 접근과 문서 브랜치의 원격 반영은 사용자 작업으로 남아 있다.
