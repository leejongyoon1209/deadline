"""공지 분석 계약. 외부 호출은 callable로 주입한다."""

def validate_extraction(notice: str, payload: dict) -> tuple[dict, int]:
    raise NotImplementedError

def fallback_extract(notice: str) -> dict:
    raise NotImplementedError

def analyze_notice(notice: str, call=None) -> dict:
    raise NotImplementedError
