"""원문 근거 검증과 보수적인 후보 추출. 모델 호출은 주입한다."""
import json
import re
from app.domain.assignments import parse_deadline

FIELDS = ('title', 'course', 'due_date', 'due_time', 'submission_method')

def empty_fields():
    return {**dict.fromkeys(FIELDS), 'checklist': [], 'evidence': {}}

def foreign_timezone(text):
    """지원하지 않는 명시적 시간대는 조용히 서울로 바꾸지 않는다."""
    return bool(re.search(r'\b(?:UTC|GMT|PST|PDT|EST|EDT|CET|CEST)\b|[+-]\d{2}:\d{2}\b|(?:America|Europe|Australia|Pacific|Asia)/(?!Seoul\b)[A-Za-z_]+', text, re.I))

def dates_in(text):
    found = []
    for match in re.finditer(r'(?<!\d)(\d{4})\s*(?:[-./]|년)\s*(\d{1,2})\s*(?:[-./]|월)\s*(\d{1,2})(?:일)?(?!\d)', text):
        value = f'{match[1]}-{int(match[2]):02d}-{int(match[3]):02d}'
        try:
            parse_deadline(value)
        except ValueError:
            continue
        if value not in found:
            found.append(value)
    return found

def validate_extraction(notice: str, payload: dict) -> tuple[dict, int]:
    if not isinstance(payload, dict):
        raise ValueError('JSON 객체가 필요합니다.')
    result = empty_fields()
    excluded = 0
    def grounded(candidate, field):
        if field in ('due_date', 'due_time') and foreign_timezone(notice):
            return None
        if not isinstance(candidate, dict):
            return None
        value, quote = candidate.get('value'), candidate.get('evidence_quote')
        if not isinstance(value, str) or not isinstance(quote, str) or not value.strip() or not quote or quote not in notice:
            return None
        value = value.strip()
        if field == 'due_date':
            if value not in dates_in(quote):
                return None
        elif value not in quote:
            return None
        try:
            if field == 'due_date':
                parse_deadline(value)
            if field == 'due_time':
                parse_deadline('2000-01-01', value)
        except ValueError:
            return None
        return value, quote
    for field in FIELDS:
        candidate = payload.get(field)
        if candidate is None:
            continue
        valid = grounded(candidate, field)
        if valid is None:
            excluded += 1
        else:
            result[field] = valid[0]
            result['evidence'][field] = valid[1]
    items = payload.get('checklist', [])
    if not isinstance(items, list):
        excluded += 1
        items = []
    seen = set()
    for item in items:
        valid = grounded(item, 'checklist')
        identity = ' '.join(valid[0].split()).casefold() if valid else None
        if valid is None or identity in seen:
            excluded += 1
            continue
        seen.add(identity)
        result['checklist'].append(valid[0])
        result['evidence'].setdefault('checklist', []).append(valid[1])
    return result, excluded

def fallback_extract(notice: str) -> dict:
    result = empty_fields()
    lines = [line.strip() for line in notice.splitlines() if line.strip()]
    if lines:
        result['title'] = lines[0][:200]
        result['evidence']['title'] = lines[0]
    dates = [] if foreign_timezone(notice) else dates_in(notice)
    if len(dates) == 1:
        result['due_date'] = dates[0]
        result['evidence']['due_date'] = next(line for line in lines if dates[0] in dates_in(line))
        times = set(re.findall(r'(?<!\d)[0-2]\d:[0-5]\d(?::[0-5]\d)?(?![\d:])', notice))
        if len(times) == 1:
            candidate = times.pop()
            try:
                parse_deadline(dates[0], candidate)
                result['due_time'] = candidate
                result['evidence']['due_time'] = next(line for line in lines if candidate in line)
            except ValueError:
                pass
    for field, pattern in [('course', r'^과목\s*[:：]\s*(.+)$'), ('submission_method', r'^제출(?:\s*방법)?\s*[:：]\s*(.+)$')]:
        match = re.search(pattern, notice, re.M)
        if match:
            result[field] = match[1].strip()
            result['evidence'][field] = match[0]
    for line in lines:
        match = re.match(r'(?:[-*•]|\d+[.)])\s+(.+)', line)
        if match and match[1] not in result['checklist']:
            result['checklist'].append(match[1])
            result['evidence'].setdefault('checklist', []).append(line)
    return result

def analyze_notice(notice: str, call=None) -> dict:
    metrics = {'calls': 0, 'failures': 0, 'excluded': 0, 'fallbacks': 0}
    fields = None
    if call is not None:
        for attempt in range(2):
            metrics['calls'] += 1
            try:
                raw = call(notice)
                if not isinstance(raw, str) or len(raw) > 100_000:
                    raise ValueError('응답 형식 또는 크기 오류')
                payload = json.loads(raw)
                fields, metrics['excluded'] = validate_extraction(notice, payload)
                break
            except json.JSONDecodeError:
                metrics['failures'] += 1
                if attempt == 0:
                    continue
            except Exception:
                metrics['failures'] += 1
                break
    source = 'llm'
    if fields is None or not fields['title'] or not fields['due_date']:
        metrics['fallbacks'] = 1
        fallback = fallback_extract(notice)
        if fields is None:
            fields, source = fallback, 'fallback'
        else:
            source = 'mixed' if any(fields[k] for k in FIELDS) or fields['checklist'] else 'fallback'
            for key in (*FIELDS, 'checklist'):
                if not fields[key]:
                    fields[key] = fallback[key]
                    if key in fallback['evidence']:
                        fields['evidence'][key] = fallback['evidence'][key]
    return {'fields': fields, 'source': source, 'metrics': metrics,
            'warnings': ['후보와 원문을 확인하세요. 누락된 연도·과목명은 직접 입력하세요.']}
