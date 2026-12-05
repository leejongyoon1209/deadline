# STEP 1 RED 실행 기록 — 제목·마감 입력 검증

작업 기준일: 2026-12-06, Asia/Seoul. 아래 수치는 실제 pytest 실행 결과다. GREEN 구현과 Git 커밋·push·배포는 수행하지 않았다.

## 작업 전 확인

- AGENTS.md, docs/design.md, docs/plan.md를 읽었다. 이번 사용자의 RED ONLY 승인이 초기 설정 단계의 이전 중단점을 갱신한다.
- 현재 브랜치: `feat/assignment-validation`.
- 초기 커밋: `4d66a324378f062f5255e6df3ec807c78ab75a07`, `chore: initialize deadline project`.
- 시작 시 커밋은 1개였고, `git status --porcelain=v1` 출력은 비어 있었다.
- pytest 9.2.0과 `Asia/Seoul` 시간대 사용을 확인했다.

## 미구현 인터페이스의 필요성과 커밋 분리

처음에는 대상 모듈이 없었다. ImportError만 발생하는 결과를 RED로 제출하지 않기 위해, 작성 전에 최소 인터페이스와 별도 준비 커밋 계획을 설명했다.

- `app/__init__.py`, `app/domain/__init__.py`: 명시적 패키지 표식.
- `app/domain/assignments.py`: `Deadline` 결과형과 함수 시그니처만 선언.
- `normalize_title(title: str) -> str`: 아직 NotImplementedError만 발생.
- `parse_deadline(due_date: str, due_time: str | None = None) -> Deadline`: 아직 NotImplementedError만 발생.
- `Deadline`: `due_at_utc`, `due_kind` 필드만 전달하며 검증 로직이 없다.

위 3개 소스 파일은 별도 `chore:` 준비 커밋 대상이다. 테스트 파일 2개는 그 다음의 `test:` 커밋 대상이며, 이 기록과 원본 로그는 별도 `docs:` 커밋 대상으로 안내한다. 에이전트가 실제 커밋한 것은 아니다.

## 구체화한 호출·예외 계약

- 제목: 앞뒤 공백을 제거한 문자열을 반환한다. 결과가 비면 ValueError다.
- 날짜: 자릿수가 고정된 `YYYY-MM-DD`다. 연도가 필요하다.
- 시각: 자릿수가 고정된 `HH:MM` 또는 `HH:MM:SS`다.
- 날짜·시각 앞뒤 공백은 자동 제거하지 않는다. 빈 시각, 소수 초, 시간대 접미사는 이 입력 형식에서 거부한다.
- 시각 생략과 명시적 None은 날짜 전용이다. 빈 문자열과 구분한다.
- 잘못된 문자열 입력은 ValueError다. 예외 메시지 자체는 고정하지 않는다.
- 반환 `due_at_utc`는 UTC 오프셋 0인 aware datetime이다.
- 반환 `due_kind`는 날짜 전용이면 `date`, 시각 포함이면 `datetime`이다.
- 문자열 이외 입력 타입의 예외 계약은 이번 단위에서 정하지 않는다.

이 세부 사항은 테스트 모듈의 한국어 docstring에도 명시했다. 현재 시각·DB·FastAPI·LLM·실제 네트워크는 사용하지 않는다.

## 테스트 입력과 기대 결과

파라미터를 포함해 제목 7건, 날짜·시각 27건, 총 34건이다. 아래 모든 거부 사례는 ValueError를 기대한다.

| 테스트 함수 | 입력 | 기대 결과 | 건수 |
|---|---|---|---:|
| `test_normal_title_is_returned_unchanged` | `HW6: DEADLINE 개발` | 동일 문자열 | 1 |
| `test_title_outer_whitespace_is_removed` | `  HW6 제출  `, `\t HW6 제출 \n` | `HW6 제출` | 2 |
| `test_empty_title_is_rejected` | 빈 문자열 | 거부 | 1 |
| `test_whitespace_only_title_is_rejected` | 공백 3개, `\n`, `\t \n \r\n` | 거부 | 3 |
| `test_valid_calendar_date_is_accepted` | `2026-12-10`, `12:00` | `2026-12-10T03:00:00+00:00`, datetime 구분 | 1 |
| `test_invalid_date_format_is_rejected` | `2026/12/10`, `2026-2-03`, `2026-02-3`, `20261210`, `12-10`, ` 2026-12-10 `, `2026-12-10T00:00:00` | 거부 | 7 |
| `test_leap_day_is_accepted` | `2028-02-29`, 시각 생략 | `2028-02-29T14:59:59.999999+00:00`, date 구분 | 1 |
| `test_impossible_calendar_date_is_rejected` | `2026-02-29`, `2026-13-01`, `2026-04-31`, `2026-00-10` | 거부 | 4 |
| `test_invalid_time_is_rejected` | `24:00`, `12:60`, `12:30:60`, `9:30`, 빈 문자열, `12:30:00.123456`, `12:30+09:00`, ` 12:30 ` | 거부 | 8 |
| `test_minute_precision_uses_zero_seconds` | `2026-12-10`, `18:05` | UTC 09:05:00, 초·마이크로초 0 | 1 |
| `test_second_precision_is_preserved` | `2026-12-10`, `18:05:07` | UTC 09:05:07 | 1 |
| `test_date_only_deadline_uses_end_of_seoul_day` | `2026-12-10`, 시각 생략 | 서울 23:59:59.999999 = UTC 14:59:59.999999, date 구분 | 1 |
| `test_none_time_is_date_only` | `2026-12-10`, None | 날짜 전용과 같은 결과 | 1 |
| `test_explicit_seoul_time_is_converted_to_utc` | `2026-01-01 00:00`, `2026-12-10 23:59:59` | 각각 `2025-12-31 15:00:00 UTC`, `2026-12-10 14:59:59 UTC` | 2 |

## 실제 실행 명령과 결과

수집 확인:

```powershell
.\.venv\Scripts\python.exe -m pytest --collect-only -q tests
```

실제 결과: 34 tests collected, 종료 코드 0. ImportError나 수집 오류는 없었다.

첫 전체 실행:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short --color=no --junitxml=docs/evidence/step1-red-junit.xml tests
```

실제 결과: `34 failed in 0.81s`, pytest 종료 코드 1. PowerShell 파이프로 출력 수집 중 한글이 깨졌다. 해당 기록은 `step1-red-pytest.txt`에 그대로 보존했고 사후 치환하지 않았다. JUnit은 pytest가 직접 생성했다.

한글 증거의 가독성을 확보하기 위해 코드 변경 없이 UTF-8로 다시 실행했다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --tb=short --color=no --junitxml=docs/evidence/step1-red-junit-utf8.xml tests
```

실제 실행에서는 위 인수를 subprocess로 전달하고 stdout/stderr를 합친 원본 바이트를 `step1-red-pytest-utf8.txt`에 저장했다. 최종 결과는 다음과 같다.

| 수집 | 통과 | 실패 | 오류 | skip | pytest 종료 코드 |
|---:|---:|---:|---:|---:|---:|
| 34 | 0 | 34 | 0 | 0 | 1 |

출력 마지막 줄은 `34 failed in 0.83s`다. JUnit의 tests=34, failures=34, errors=0, skipped=0을 별도로 읽어 확인했다. 실패 메시지 34건 모두 NotImplementedError다.

## RED 판단과 한계

수집과 import는 성공했고 각 테스트가 실제 대상 함수를 호출한 뒤 실패했다. 정상 입력은 요구된 반환값 대신 NotImplementedError가 발생했고, 잘못된 입력은 요구된 ValueError 대신 NotImplementedError가 발생했다. 테스트는 NotImplementedError 자체를 기대하거나 무조건 실패하도록 작성하지 않았다.

따라서 기능 미구현을 드러내는 초기 RED다. 이미 구현된 업무 규칙에서 경계 결함을 발견한 결과는 아니다. 아직 규칙별 분기 실행이나 올바른 거부 동작을 검증하지 못했으며, GREEN에서 해당 기대값을 실제로 만족시켜야 한다.

## 변경 요약과 다음 단계

기존 추적 파일은 수정하지 않았다. 신규 파일은 준비 소스 3개, 테스트 2개, 이 문서와 실행 기록 5개다. 모두 미커밋·미stage 상태다. 기존 `.gitkeep`은 유지했다. 준비 함수 본문은 NotImplementedError만 발생시키며 실제 검증·정규화·시간 변환은 없다.

Git no-index diff에서 준비 소스는 29줄, 테스트는 203줄 추가다. 소스·테스트의 whitespace 문제는 발견하지 못했다. 보조 점검 스크립트가 최초에 no-index diff의 정상 차이 종료 코드 1을 오류로 취급했으나, 반환 코드와 출력의 의미를 바로잡아 재확인했다. pytest 결과나 소스·테스트는 이 과정에서 변경하지 않았다.

실행 대상의 파일 바이트 SHA-256은 다음과 같다. 로그 생성 후 소스·테스트가 바뀌지 않았는지 비교할 수 있다.

| 파일 | SHA-256 |
|---|---|
| `app/__init__.py` | `0fc12b1c5abecd82d0f4a40a5ca63f5d8d9c2b06ae3d2921eb89e0ce0a5248f9` |
| `app/domain/__init__.py` | `e5cdc182f54a5e2ec866364302cdce959ada336a273c3d0b7d16a003bc9cc2ba` |
| `app/domain/assignments.py` | `b319bbba036fb69b8c4650fed94c38b4bbe1950586778759811ea196a287d214` |
| `tests/unit/test_title_validation.py` | `fd30b2130c545c25304032662d8a8c1c1d82f019e6c990705a1c2ddf55b7b41b` |
| `tests/unit/test_deadline_validation.py` | `e5665469848fed3b54ad8bf4093030eb960e13dd02d511da4d211a242e22f139` |

검토 후 사용자가 준비 커밋과 테스트만의 커밋을 분리해 수행한다. 이후 별도의 GREEN 승인이 있으면 제목 정리·빈 값 거부, 고정 형식 검증, 표준 라이브러리의 달력 검증, 서울 마감 구성·UTC 변환과 입력 종류 보존만 최소 구현한다. 상태·D-day·정렬·DB·API·LLM은 추가하지 않는다.
