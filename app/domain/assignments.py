"""제목과 서울 기준 마감 입력을 검증하는 순수 도메인 로직."""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class Deadline:
    """정규화한 UTC 시각과 원래 입력의 날짜 전용 여부를 전달한다."""

    due_at_utc: datetime
    due_kind: Literal["date", "datetime"]


def normalize_title(title: str) -> str:
    """앞뒤 공백을 제거하고 결과가 비면 ValueError를 발생시킨다."""
    normalized = title.strip()
    if not normalized:
        raise ValueError("과제 제목은 비어 있을 수 없습니다.")
    return normalized


def parse_deadline(due_date: str, due_time: str | None = None) -> Deadline:
    """고정 형식의 날짜·시각을 검증하고 UTC 시각과 입력 종류를 반환한다."""
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", due_date) is None:
        raise ValueError("날짜는 YYYY-MM-DD 형식이어야 합니다.")
    parsed_date = date.fromisoformat(due_date)

    due_kind: Literal["date", "datetime"]
    if due_time is None:
        parsed_time = time.max
        due_kind = "date"
    else:
        if re.fullmatch(r"[0-9]{2}:[0-9]{2}(?::[0-9]{2})?", due_time) is None:
            raise ValueError("시각은 HH:MM 또는 HH:MM:SS 형식이어야 합니다.")
        parsed_time = time.fromisoformat(due_time)
        due_kind = "datetime"

    local_deadline = datetime.combine(
        parsed_date, parsed_time, tzinfo=ZoneInfo("Asia/Seoul")
    )
    return Deadline(
        due_at_utc=local_deadline.astimezone(timezone.utc),
        due_kind=due_kind,
    )


def assignment_status(due_at: datetime, is_submitted: bool, now: datetime) -> str:
    if now.utcoffset() is None or due_at.utcoffset() is None:
        raise ValueError("시간대가 있는 시각이 필요합니다.")
    if is_submitted:
        return "completed"
    remaining = due_at.astimezone(timezone.utc) - now.astimezone(timezone.utc)
    if remaining < timedelta(0):
        return "overdue"
    return "urgent" if remaining <= timedelta(hours=72) else "active"


def d_day(due_at: datetime, now: datetime) -> int:
    if now.utcoffset() is None or due_at.utcoffset() is None:
        raise ValueError("시간대가 있는 시각이 필요합니다.")
    seoul = ZoneInfo("Asia/Seoul")
    return (due_at.astimezone(seoul).date() - now.astimezone(seoul).date()).days


def sort_assignments(tasks: list[dict]) -> list[dict]:
    return sorted(tasks, key=lambda t: (bool(t["is_submitted"]), t["due_at_utc"], t["id"]))


def checklist_progress(items: list[dict]) -> int:
    return sum(bool(i["is_done"]) for i in items) * 100 // len(items) if items else 0
