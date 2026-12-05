# STEP 1 GREEN 실행 기록 — 제목·마감 입력 검증

작업 기준일: 2026-12-06, Asia/Seoul. 사용자가 첫 RED와 GREEN 범위를 승인한 뒤 수행했다. 이 문서의 수치는 실제 실행 결과다. Git 커밋·push·배포와 다음 단위의 구현은 수행하지 않았다.

## 1. 사전 확인

- AGENTS.md와 승인된 docs/design.md를 읽었다. 사용자의 이번 명시적 승인이 GREEN 범위를 갱신한다.
- 브랜치: `feat/assignment-validation`.
- 시작 HEAD: `7115a7a2b3ea73bccd3c50c6a32d6c79a0fe5e96`.
- 초기 커밋: `4d66a32`, `chore: initialize deadline project`.
- 준비 커밋: `418d1372860af0834d3a09cda7085d336c565ad8`, `chore: scaffold assignment validation interfaces`.
- RED 테스트 커밋: `b3229c811c4aed8d06f4296ab59b34fbbcdbf25c`, `test: define assignment input validation`.
- 준비·테스트 커밋이 현재 HEAD의 조상임을 확인했다. RED 커밋의 파일 목록은 기존 테스트 파일 2개뿐이다.
- 시작 시 작업 트리는 깨끗했고, 테스트는 RED 커밋과 diff가 없었다.

## 2. RED 재확인

구현 전에 아래 명령을 실제 실행했다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --tb=short --color=no --junitxml=docs/evidence/step1-green-red-recheck.xml tests
```

결과: `34 failed in 0.61s`, pytest 종료 코드 1. JUnit으로 34건 실패, 오류 0, skip 0을 확인했다. 모든 실패 메시지는 미구현 함수의 NotImplementedError였다. ImportError나 수집 오류가 아니었다.

## 3. 최소 구현

수정한 구현 파일은 `app/domain/assignments.py` 하나다.

| 함수 | 구현 |
|---|---|
| `normalize_title` | str.strip으로 앞뒤 공백 제거, 빈 결과는 ValueError, 나머지는 반환 |
| `parse_deadline` | 정규표현식 fullmatch로 고정 형식 검사, date/time.fromisoformat으로 달력·시각 유효성 검사 |
| 마감 정규화 | 시각 생략·None은 time.max, 지정 시각은 분·초 정밀도 유지, ZoneInfo로 서울 기준 구성 후 UTC 변환 |
| 결과 | 기존 Deadline 결과형에 due_at_utc와 date/datetime 구분 보존 |

특정 연도·공지·테스트 입력을 위한 분기는 없다. 윤년은 표준 라이브러리의 달력 검증을 사용한다. 외부 의존성은 추가하지 않았고 기존 tzdata를 사용한다. 상태·D-day·정렬·체크리스트·DB·HTTP API·LLM을 구현하지 않았다.

실행한 구현 파일 바이트의 SHA-256은 `801ec68ab0fcc1b24d14305cce5c590fc0d8e7985426da8ef752b274327738ac`다. 이 구현은 아직 커밋하지 않았다.

## 4. 전체 GREEN 실행

실제 명령:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --tb=short --color=no --junitxml=docs/evidence/step1-green-junit.xml
```

pytest 설정의 전체 tests 경로를 실행했다. 출력과 stderr를 합쳐 수집했고 실제 결과는 다음과 같다.

| 실행 | 전체 | 통과 | 실패 | 오류 | skip | 종료 코드 | 실제 출력 |
|---|---:|---:|---:|---:|---:|---:|---|
| 구현 전 RED | 34 | 0 | 34 | 0 | 0 | 1 | 34 failed in 0.61s |
| 전체 GREEN | 34 | 34 | 0 | 0 | 0 | 0 | 34 passed in 0.40s |
| DB·네트워크 차단 확인 | 34 | 34 | 0 | 0 | 0 | 0 | 34 passed in 0.28s |

JUnit에서도 각 집계를 확인했다. 세 실행의 `(classname, name)` 집합이 같고 각각 34개임을 비교했다. 테스트를 줄이거나 skip·xfail로 우회하지 않았다.

## 5. DB·네트워크 독립 실행

같은 Python 인터프리터의 별도 프로세스에서 아래 감사 후크를 설치한 뒤 전체 pytest를 다시 실행했다. 실행 환경에 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`을 전달했고 기존 테스트·pytest 설정은 수정하지 않았다.

```python
import json
import sys

blocked = []
blocked_events = {
    "sqlite3.connect", "socket.__new__", "socket.connect",
    "socket.getaddrinfo", "socket.bind", "socket.sendto",
}

def block_external_io(event, args):
    if event in blocked_events:
        blocked.append(event)
        raise RuntimeError("DB/network access blocked during pure unit verification")

sys.addaudithook(block_external_io)
import pytest

result = pytest.main([
    "-q", "--tb=short", "--color=no",
    "--junitxml=docs/evidence/step1-green-isolation.xml",
])
print(json.dumps({
    "blocked_events": sorted(blocked_events),
    "blocked_attempts": blocked,
    "pytest_exit_code": int(result),
}))
sys.exit(1 if blocked else int(result))
```

실제 결과는 전체 34건 통과, `blocked_attempts: []`, 종료 코드 0이다. 도메인 구현의 import는 re, dataclasses, datetime, typing, zoneinfo뿐이다. 이는 이번 순수 Python 경로에 대한 확인이며 OS 수준의 패킷 추적이나 모든 네이티브 라이브러리를 통제하는 보안 샌드박스 검증은 아니다.

## 6. 기존 테스트 불변 확인

다음 Git 검사에서 diff 없이 종료 코드 0을 확인했다.

```powershell
git --no-optional-locks diff --exit-code b3229c8 -- tests
git --no-optional-locks diff --exit-code -- tests
git --no-optional-locks diff --cached --exit-code
```

파일 바이트의 SHA-256도 RED 단계 및 구현 전과 같다.

| 파일 | SHA-256 |
|---|---|
| `tests/unit/test_title_validation.py` | `fd30b2130c545c25304032662d8a8c1c1d82f019e6c990705a1c2ddf55b7b41b` |
| `tests/unit/test_deadline_validation.py` | `e5665469848fed3b54ad8bf4093030eb960e13dd02d511da4d211a242e22f139` |

## 7. 변경 목록과 로그 처리

기존 추적 파일 변경은 구현 1건, `app/domain/assignments.py`의 31줄 추가·10줄 삭제뿐이다. 기존 테스트·의존성·설정·과거 RED 기록은 변경하지 않았다.

신규 증빙 파일은 다음 7개다.

| 파일 | 내용 |
|---|---|
| `step1-green.md` | 이 실행 보고서 |
| `step1-green-red-recheck.txt` | 구현 전 RED 실제 출력 |
| `step1-green-red-recheck.xml` | 구현 전 RED JUnit |
| `step1-green-pytest.txt` | 전체 GREEN 실제 출력 |
| `step1-green-junit.xml` | 전체 GREEN JUnit |
| `step1-green-isolation.txt` | 연결을 차단한 실행 결과와 접근 시도 기록 |
| `step1-green-isolation.xml` | 연결을 차단한 실행의 JUnit |

Windows의 CR 제어문자가 신규 로그의 Git whitespace 검사에서 검출됐다. 실제 출력 원본 6개를 `artifacts/step1-green/raw/`에 바이트 단위로 보존하고, 커밋 대상 증빙 파일에서는 CR을 제거해 LF 줄 끝으로 정리했다. 내용·기대값·판정·건수는 바꾸지 않았다. 원본과 정리 후 SHA-256은 `artifacts/step1-green/manifest.json`에 기록했다. artifacts는 기존 .gitignore에서 제외된다.

구현의 `git diff --check`와 정리 후 신규 증빙의 no-index whitespace 검사에서 문제는 없었다. Git의 LF→CRLF 알림은 저장소 줄 끝 설정에 관한 경고이며 전역 설정은 변경하지 않았다.

## 8. 검증 한계와 잠재적 문제

- 이번 계약은 문자열 입력으로 한정한다. 문자열 이외 입력의 예외형은 미정이며 향후 API 입력 경계에서 정해야 한다.
- Asia/Seoul 해석에는 사용 가능한 시간대 데이터가 필요하다. 이번 .venv에서는 확인했지만 CI·Docker에서는 미확인이다.
- 기존 34건은 지정 형식과 현대 날짜를 중심으로 검증한다. 극단 연도와 역사적 시간대 전환은 검증하지 않았다.
- 오류를 숨기기 위한 테스트 변경은 하지 않았다. 향후 계약을 넓힐 경우 새 RED부터 처리한다.

## 9. 사용자 커밋 절차

구현만 커밋하는 명령:

```powershell
git add -- app/domain/assignments.py
git diff --cached --check
git diff --cached --name-only
git diff --cached -- app/domain/assignments.py
git commit -m "feat: validate assignment inputs"
```

staged 목록이 구현 1건뿐임을 검토한 뒤 커밋한다. 증빙은 이후 별도 커밋할 수 있다.

```powershell
$greenEvidence = @(
    'docs/evidence/step1-green.md',
    'docs/evidence/step1-green-red-recheck.txt',
    'docs/evidence/step1-green-red-recheck.xml',
    'docs/evidence/step1-green-pytest.txt',
    'docs/evidence/step1-green-junit.xml',
    'docs/evidence/step1-green-isolation.txt',
    'docs/evidence/step1-green-isolation.xml'
)
git add -- $greenEvidence
git diff --cached --check
git diff --cached --name-only
git commit -m "docs: record assignment validation green evidence"
```

## 10. 다음 상태·D-day 단위의 RED 계획

여기에는 계획만 적는다. 다음 단위의 테스트·인터페이스·구현은 작성하지 않았다.

- 외부에서 aware now를 주입하고 시스템 현재 시각을 읽지 않는다.
- 제출 완료는 과거·미래 마감에 우선해 완료가 된다.
- 미완료의 마감 직전·동일 시각·1마이크로초 이후를 구분한다.
- 남은 시간 72시간 정각, 72시간+1마이크로초, 마감과 동일 시각, 이미 초과를 검증한다.
- 날짜 전용 마감의 당일 마지막 시각과 다음 날 00:00을 검증한다.
- D-day는 서울 달력 날짜 차이로 오늘 0, 내일 1, 어제 -1이다.
- 서울 자정 전후, UTC와 서울 날짜가 다른 입력, 같은 순간의 다른 시간대 표현을 검증한다.
- naive now는 거부한다. 제출 완료 취소 후에는 미완료 플래그와 주입 시각으로 재계산한다.

사용자의 GREEN 검토·커밋과 다음 RED의 명시적 지시를 기다리며 중단한다.
