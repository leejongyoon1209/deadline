"""STEP 1 RED를 위한 호출 계약만 선언한다. 업무 규칙은 미구현이다.

이 파일과 패키지 표식은 테스트와 분리한 준비 커밋 대상이다.
잘못된 입력의 ValueError 검증·정규화는 GREEN에서 구현한다.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal


@dataclass(frozen=True)
class Deadline:
    """정규화한 UTC 시각과 원래 입력의 날짜 전용 여부를 전달한다."""

    due_at_utc: datetime
    due_kind: Literal["date", "datetime"]


def normalize_title(title: str) -> str:
    """앞뒤 공백을 정리하고 빈 제목이면 ValueError를 발생시킬 계약이다."""
    raise NotImplementedError("RED 준비: 제목 검증은 아직 구현하지 않았습니다.")


def parse_deadline(due_date: str, due_time: str | None = None) -> Deadline:
    """서울 기준 고정 형식 입력을 검증하고 UTC 결과를 반환할 계약이다."""
    raise NotImplementedError("RED 준비: 마감일 검증은 아직 구현하지 않았습니다.")
