"""마감 입력 검증의 구체적 호출·예외 계약.

날짜는 YYYY-MM-DD, 시각은 HH:MM 또는 HH:MM:SS로 자릿수를 고정한다.
제목과 달리 날짜·시각의 앞뒤 공백은 자동 제거하지 않는다.
시각 생략 또는 None만 날짜 전용이다. 빈 문자열은 잘못된 시각이다.
잘못된 문자열은 ValueError이며 예외 메시지는 검사하지 않는다.
반환값은 due_at_utc(시간대가 있는 UTC datetime), due_kind(date/datetime)를 갖는다.
입력 문자열 외의 타입에 대한 예외 계약은 이번 테스트 범위에서 정하지 않는다.
DB, 실제 네트워크, 시스템 현재 시각을 사용하지 않는다.
"""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.domain.assignments import parse_deadline


pytestmark = pytest.mark.unit


def test_valid_calendar_date_is_accepted():
    result = parse_deadline("2026-12-10", "12:00")

    assert result.due_at_utc == datetime(2026, 12, 10, 3, tzinfo=timezone.utc)
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "datetime"


@pytest.mark.parametrize(
    "due_date",
    [
        "2026/12/10",
        "2026-2-03",
        "2026-02-3",
        "20261210",
        "12-10",
        " 2026-12-10 ",
        "2026-12-10T00:00:00",
    ],
    ids=[
        "slash-separated",
        "unpadded-month",
        "unpadded-day",
        "compact-date",
        "missing-year",
        "outer-whitespace",
        "datetime-in-date-field",
    ],
)
def test_invalid_date_format_is_rejected(due_date):
    with pytest.raises(ValueError):
        parse_deadline(due_date)


def test_leap_day_is_accepted():
    result = parse_deadline("2028-02-29")

    assert result.due_at_utc == datetime(
        2028, 2, 29, 14, 59, 59, 999999, tzinfo=timezone.utc
    )
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "date"


@pytest.mark.parametrize(
    "due_date",
    ["2026-02-29", "2026-13-01", "2026-04-31", "2026-00-10"],
    ids=["non-leap-february", "month-thirteen", "april-thirty-one", "month-zero"],
)
def test_impossible_calendar_date_is_rejected(due_date):
    with pytest.raises(ValueError):
        parse_deadline(due_date, "12:00")


@pytest.mark.parametrize(
    "due_time",
    [
        "24:00",
        "12:60",
        "12:30:60",
        "9:30",
        "",
        "12:30:00.123456",
        "12:30+09:00",
        " 12:30 ",
    ],
    ids=[
        "hour-twenty-four",
        "minute-sixty",
        "second-sixty",
        "unpadded-hour",
        "empty-time",
        "fractional-seconds",
        "offset-suffix",
        "outer-whitespace",
    ],
)
def test_invalid_time_is_rejected(due_time):
    with pytest.raises(ValueError):
        parse_deadline("2026-12-10", due_time)


def test_minute_precision_uses_zero_seconds():
    result = parse_deadline("2026-12-10", "18:05")

    assert result.due_at_utc == datetime(2026, 12, 10, 9, 5, tzinfo=timezone.utc)
    assert result.due_at_utc.second == 0
    assert result.due_at_utc.microsecond == 0
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "datetime"


def test_second_precision_is_preserved():
    result = parse_deadline("2026-12-10", "18:05:07")

    assert result.due_at_utc == datetime(2026, 12, 10, 9, 5, 7, tzinfo=timezone.utc)
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "datetime"


def test_date_only_deadline_uses_end_of_seoul_day():
    result = parse_deadline("2026-12-10")

    assert result.due_at_utc == datetime(
        2026, 12, 10, 14, 59, 59, 999999, tzinfo=timezone.utc
    )
    assert result.due_at_utc.astimezone(ZoneInfo("Asia/Seoul")) == datetime(
        2026, 12, 10, 23, 59, 59, 999999, tzinfo=ZoneInfo("Asia/Seoul")
    )
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "date"


def test_none_time_is_date_only():
    result = parse_deadline("2026-12-10", None)

    assert result.due_at_utc == datetime(
        2026, 12, 10, 14, 59, 59, 999999, tzinfo=timezone.utc
    )
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "date"


@pytest.mark.parametrize(
    ("due_date", "due_time", "expected_utc"),
    [
        ("2026-01-01", "00:00", datetime(2025, 12, 31, 15, tzinfo=timezone.utc)),
        (
            "2026-12-10",
            "23:59:59",
            datetime(2026, 12, 10, 14, 59, 59, tzinfo=timezone.utc),
        ),
    ],
    ids=["midnight-crosses-utc-year", "late-evening"],
)
def test_explicit_seoul_time_is_converted_to_utc(due_date, due_time, expected_utc):
    result = parse_deadline(due_date, due_time)

    assert result.due_at_utc == expected_utc
    assert result.due_at_utc.utcoffset() == timedelta(0)
    assert result.due_kind == "datetime"
