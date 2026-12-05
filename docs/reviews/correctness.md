# 정확성 서브에이전트 리뷰

검토 기준 SHA: `60ae24042ae7a61fbcd9b126bc6ee80de6be2481`.

AGENTS.md, 입력·상태·추출 로직, SQLite 저장소, API와 관련 단위·통합 테스트를 읽었다. 아래 두 항목은 순수 함수와 임시 SQLite·프로세스 내부 TestClient로 실제 재현했다. 구현·테스트·Git은 변경하지 않았고 실제 네트워크·LLM·운영 서비스를 사용하지 않았다. 전체 pytest의 재실행은 이 리뷰에서 하지 않았다.

## C1. 명시된 다른 시간대를 서울 시각으로 바꾸어 채택함 — P1, 확인됨

- 위치: `app/domain/extraction.py` 35~44행 및 79~87행. 검토 기준 SHA의 줄 번호다.
- 입력 원문: `HW6\n마감: 2026-12-10 23:59 UTC`.
- 재현: 아래 순수 함수를 프로젝트 `.venv` Python에서 실행했다. 모델 응답은 직접 만든 가짜 자료이며 실호출이 아니다.

```python
from app.domain.extraction import validate_extraction, fallback_extract
from app.domain.assignments import parse_deadline

notice = 'HW6\n마감: 2026-12-10 23:59 UTC'
quote = '마감: 2026-12-10 23:59 UTC'
payload = {
    'title': {'value': 'HW6', 'evidence_quote': 'HW6'},
    'due_date': {'value': '2026-12-10', 'evidence_quote': quote},
    'due_time': {'value': '23:59', 'evidence_quote': quote},
}
print(validate_extraction(notice, payload))
fields = fallback_extract(notice)
print(fields['due_date'], fields['due_time'])
print(parse_deadline(fields['due_date'], fields['due_time']).due_at_utc)
```

- 실제 결과: LLM 검증은 날짜 `2026-12-10`, 시각 `23:59`를 제외 0건으로 채택했다. Fallback도 같은 날짜·시각을 채택했다. 이를 등록용 파서에 넣은 UTC 결과는 `2026-12-10T14:59:00+00:00`이다.
- 기대 결과: 설계 문서의 다른 시간대 처리 규칙에 따라 UTC를 서울로 조용히 재해석하지 않아야 한다. MVP에서 다른 시간대를 지원하지 않는다면 날짜·시각을 미확정으로 두고 직접 확인을 요청해야 한다. 원문 UTC 마감은 `23:59 UTC`이므로 현재 후보를 서울 입력으로 등록하면 9시간 빠르게 저장된다.
- 원인: 근거 문자열 존재와 숫자 형식만 검사하고 날짜·시각의 시간대 문맥은 무시한다. Fallback도 공지 전체에서 날짜·시각만 추출한다.
- 최소 수정안: 원문 또는 해당 날짜 근거에 명시된 UTC/GMT/비서울 offset 등 지원하지 않는 시간대 표기를 감지하면 LLM·Fallback 양쪽에서 해당 마감을 확정하지 않는다. 지원하는 KST/Asia/Seoul의 범위는 명시한다. 실제 시간대 변환 기능을 크게 확장할 필요는 없다.
- 회귀 테스트안: 위 원문에 대해 가짜 LLM 검증과 Fallback 모두 미확정 마감을 반환하고, 직접 확인 안내가 있는지 검사한다. 현재 일반 서울 공지의 통과 기대값은 유지한다.

## C2. 체크리스트 하위 추가가 상한을 우회해 과제 수정을 막음 — P2, 확인됨

- 위치: `app/main.py` 30행, 93~100행, 107~110행과 `app/adapters/sqlite.py` 89~92행. 검토 기준 SHA의 줄 번호다.
- 재현: 임시 DB로 아래 프로세스 내부 클라이언트 요청을 실행했다.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from app.main import create_app

with TemporaryDirectory() as directory:
    client = TestClient(create_app(Path(directory) / 'review.sqlite3', provider=None))
    task = client.post('/api/tasks', json={
        'title': 'HW6', 'due_date': '2026-12-10',
        'checklist': [{'text': str(i)} for i in range(100)],
    }).json()
    added = client.post(f'/api/tasks/{task["id"]}/checklist', json={'text': '101번째'})
    completed = client.patch(f'/api/tasks/{task["id"]}', json={'is_submitted': True})
    print(added.status_code)
    print(len(client.get('/api/tasks').json()[0]['checklist']))
    print(completed.status_code, completed.json())
```

- 실제 결과: 항목 추가 `201`, 저장 항목 수 `101`, 제출 완료 변경 `422`와 `입력값을 확인하세요.` 응답.
- 기대 결과: 과제 생성·수정에 적용하는 상한과 하위 추가 경로가 일관돼야 한다. 101번째 추가를 거부하고 기존 100개와 과제의 정상 수정·제출 완료 기능을 보존해야 한다.
- 원인: 전체 과제 모델은 100개 제한을 적용하지만 단일 항목 추가에는 총개수 검사가 없다. 이후 어떤 과제 PATCH도 기존 항목 전체를 TaskInput에 넣어 재검증하므로 제한을 넘은 상태가 수정 불가 상태가 된다.
- 최소 수정안: 단일 추가 트랜잭션 안에서 현재 항목 수를 확인해 상한에 도달하면 422로 거부한다. 동시에 들어오는 두 추가 요청도 제한을 우회하지 않도록 개수 검사와 INSERT를 하나의 쓰기 트랜잭션으로 처리한다.
- 회귀 테스트안: 100개 생성 후 단일 추가는 422, 목록은 100개 유지, 제출 완료 PATCH는 200인지 검증한다.

## 확인 범위와 미확인

- 확인: 상태·D-day가 외부 now를 사용하고 완료 상태가 우선되는 구조, 체크리스트 진행률과 제출 완료가 분리된 구조, 분석 API가 직접 과제를 등록하지 않는 경로.
- 실제 재현 추가 관찰: 완료된 과제 제목만 수정해도 submitted_at_utc가 수정 시각으로 바뀐다. MVP의 현재 UI에는 완료 시각이 표시되지 않으므로 이번 우선 수정 두 건에는 포함하지 않았다. 향후 완료 시각을 사용자에게 제공할 때 최초 제출 완료 시각 보존 정책을 정할 수 있다.
- 미확인: 실제 ChatKHU 응답, 실서비스 화면 조작, Docker·원격 배포, 동시성 부하. 이 리뷰에서 성공했다고 주장하지 않는다.

수정 채택 여부와 실제 test/fix 커밋은 메인 에이전트가 별도 기록한다.

## 후속 재검토 — 기존 두 지적 해결 확인

- 회귀 테스트 커밋: `6289386a7edacd36fc708f9d4b39ed411825c3c8` (`test: reproduce reviewed correctness and rollout defects`).
- 수정 커밋: `109415b1c477d67c4db58d72155b415b0e4a1d72` (`fix: resolve reviewed extraction and deployment defects`).
- 테스트 커밋이 수정 커밋보다 먼저 기록된 이력을 확인했다. 이 후속 검토에서는 구현·테스트·커밋을 변경하지 않았다.

기존 두 시나리오의 회귀 테스트를 실제로 다시 실행했다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q tests/test_review_regressions.py::test_explicit_foreign_timezone_stays_unconfirmed tests/test_review_regressions.py::test_checklist_limit_preserves_ability_to_submit
```

실제 결과: `2 passed, 1 warning in 0.60s`, 종료 코드 0. 경고는 Starlette TestClient가 참조하는 AnyIO BlockingPortal 별칭의 사용 중단 안내였다. 가짜 LLM 자료와 임시 DB의 프로세스 내부 요청만 사용했으며 실제 네트워크·LLM·운영 서버는 사용하지 않았다.

| 기존 지적 | 정적 수정 확인 | 직접 재실행 결과 | 판정 |
|---|---|---|---|
| C1, 명시적 UTC의 서울 재해석 | `foreign_timezone`을 LLM 날짜·시각 검증과 Fallback 날짜 추출 양쪽에 적용 | 기존 UTC 원문에서 날짜·시각 모두 None, LLM 제외 2건 | 기존 재현 시나리오 해결 |
| C2, 체크리스트 100개 상한 우회 | 항목 추가의 `BEGIN IMMEDIATE` 쓰기 트랜잭션 안에서 개수 검사 후 INSERT | 101번째 추가 422, 저장 항목 100개 유지, 제출 완료 PATCH 200 | 기존 재현 시나리오 해결 |

재검토 범위는 위 두 결함이다. 모든 시간대 표기나 동시성 부하를 추가로 검증했다고 주장하지 않는다. 전체 82건 통과는 메인 에이전트의 확인 결과로 전달받았으며, 이 후속 리뷰의 직접 실행 범위는 위 2건이다.
