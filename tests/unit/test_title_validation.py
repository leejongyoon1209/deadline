"""제목 입력 계약: 앞뒤 공백 제거, 빈 결과는 ValueError.

예외 메시지는 계약에 포함하지 않는다. 정상 문자열의 내부 내용은 보존한다.
DB, 웹 프레임워크, LLM, 현재 시각을 사용하지 않는다.
"""

import pytest

from app.domain.assignments import normalize_title


pytestmark = pytest.mark.unit


def test_normal_title_is_returned_unchanged():
    assert normalize_title("HW6: DEADLINE 개발") == "HW6: DEADLINE 개발"


@pytest.mark.parametrize(
    "title",
    ["  HW6 제출  ", "\t HW6 제출 \n"],
    ids=["spaces", "tabs-and-newline"],
)
def test_title_outer_whitespace_is_removed(title):
    assert normalize_title(title) == "HW6 제출"


def test_empty_title_is_rejected():
    with pytest.raises(ValueError):
        normalize_title("")


@pytest.mark.parametrize(
    "title",
    ["   ", "\n", "\t \n \r\n"],
    ids=["spaces-only", "newline-only", "mixed-whitespace"],
)
def test_whitespace_only_title_is_rejected(title):
    with pytest.raises(ValueError):
        normalize_title(title)
