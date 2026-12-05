"""실제 네트워크 없이 근거·날짜·재시도·Fallback·통계를 검증한다."""
import json
import httpx
import pytest
from app.domain.extraction import validate_extraction, fallback_extract, analyze_notice
from app.adapters.chatkhu import make_chatkhu_call

NOTICE = '과목: 오픈소스\nHW6 보고서\n마감: 2026-12-10 23:59\n제출: LMS\n- PDF 제출\n- 코드 첨부'

def payload():
    return {
        'title': {'value': 'HW6 보고서', 'evidence_quote': 'HW6 보고서'},
        'course': {'value': '오픈소스', 'evidence_quote': '과목: 오픈소스'},
        'due_date': {'value': '2026-12-10', 'evidence_quote': '마감: 2026-12-10 23:59'},
        'due_time': {'value': '23:59', 'evidence_quote': '마감: 2026-12-10 23:59'},
        'submission_method': {'value': 'LMS', 'evidence_quote': '제출: LMS'},
        'checklist': [{'value': 'PDF 제출', 'evidence_quote': '- PDF 제출'}],
    }

def test_grounded_fields_and_optional_course_are_retained():
    fields, excluded = validate_extraction(NOTICE, payload())
    assert fields['title'] == 'HW6 보고서'
    assert fields['course'] == '오픈소스'
    assert fields['due_date'] == '2026-12-10'
    assert excluded == 0

def test_false_evidence_and_unsupported_value_are_excluded():
    data = payload()
    data['title'] = {'value': '가짜', 'evidence_quote': 'HW6 보고서'}
    data['course'] = {'value': '오픈소스', 'evidence_quote': '원문에 없는 인용'}
    fields, excluded = validate_extraction(NOTICE, data)
    assert fields['title'] is None and fields['course'] is None
    assert excluded == 2

@pytest.mark.parametrize('date', ['2026-02-29', '12-10'])
def test_invalid_or_yearless_date_is_not_confirmed(date):
    data = {'due_date': {'value': date, 'evidence_quote': date}}
    fields, excluded = validate_extraction(date, data)
    assert fields['due_date'] is None and excluded == 1

def test_duplicate_requirements_are_removed():
    data = payload()
    data['checklist'] *= 2
    fields, excluded = validate_extraction(NOTICE, data)
    assert fields['checklist'] == ['PDF 제출'] and excluded == 1

def test_fallback_extracts_candidates_but_never_guesses_year():
    assert fallback_extract(NOTICE)['due_date'] == '2026-12-10'
    assert fallback_extract(NOTICE)['checklist'] == ['PDF 제출', '코드 첨부']
    assert fallback_extract('HW6\n12월 10일까지 제출')['due_date'] is None

def test_missing_provider_uses_fallback_without_call():
    result = analyze_notice(NOTICE)
    assert result['metrics'] == {'calls': 0, 'failures': 0, 'excluded': 0, 'fallbacks': 1}
    assert result['source'] == 'fallback'

def test_invalid_json_retries_once_then_succeeds():
    replies = iter(['invalid', json.dumps(payload())])
    result = analyze_notice(NOTICE, lambda text: next(replies))
    assert result['metrics'] == {'calls': 2, 'failures': 1, 'excluded': 0, 'fallbacks': 0}
    assert result['source'] == 'llm'

def test_invalid_json_twice_uses_fallback_and_stops():
    calls = []
    def fake(text):
        calls.append(text)
        return 'invalid'
    result = analyze_notice(NOTICE, fake)
    assert len(calls) == 2
    assert result['metrics']['failures'] == 2 and result['metrics']['fallbacks'] == 1

@pytest.mark.parametrize('reply', [None, '[]'])
def test_transport_or_schema_failure_does_not_retry(reply):
    calls = []
    def fake(text):
        calls.append(text)
        if reply is None:
            raise RuntimeError('sensitive-provider-detail')
        return reply
    result = analyze_notice(NOTICE, fake)
    assert len(calls) == 1 and result['metrics']['failures'] == 1
    assert result['metrics']['fallbacks'] == 1
    assert 'sensitive-provider-detail' not in json.dumps(result)

def test_provider_client_uses_mock_transport_and_configured_model():
    seen = []
    def handler(request):
        seen.append(json.loads(request.content))
        assert str(request.url) == 'https://provider.invalid/v1/chat/completions'
        assert request.headers['Authorization'] == 'Bearer test-only'
        return httpx.Response(200, json={'choices': [{'message': {'content': '{}'}}]})
    call = make_chatkhu_call('test-only', 'https://provider.invalid/v1', 'fake-model', httpx.MockTransport(handler))
    assert call(NOTICE) == '{}'
    assert seen[0]['model'] == 'fake-model'
    assert seen[0]['messages'][-1]['content'] == NOTICE

def test_missing_settings_disable_provider():
    assert make_chatkhu_call('', '', '') is None
