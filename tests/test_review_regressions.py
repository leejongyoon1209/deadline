"""실제 서브에이전트 발견 사항과 제공사 문서·화면 검토 회귀 검사."""
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from app.domain.extraction import validate_extraction, fallback_extract
from app.adapters.chatkhu import make_chatkhu_call
from app.main import create_app
from app.deployment import deploy
from tests.deployment.test_rollout import DockerFake

def test_explicit_foreign_timezone_stays_unconfirmed():
    notice = '마감: 2026-12-10 23:59 UTC'
    payload = {key: {'value': value, 'evidence_quote': notice} for key, value in [('due_date', '2026-12-10'), ('due_time', '23:59')]}
    fields, excluded = validate_extraction(notice, payload)
    assert fields['due_date'] is None and fields['due_time'] is None and excluded == 2
    fallback = fallback_extract(notice)
    assert fallback['due_date'] is None and fallback['due_time'] is None

def test_checklist_limit_preserves_ability_to_submit(tmp_path):
    c = TestClient(create_app(tmp_path / 'db.sqlite3', provider=None))
    data = {'title': 'HW6', 'due_date': '2026-12-10', 'checklist': [{'text': str(i)} for i in range(100)]}
    task = c.post('/api/tasks', json=data).json()
    assert c.post(f"/api/tasks/{task['id']}/checklist", json={'text': '101번째'}).status_code == 422
    assert len(c.get('/api/tasks').json()[0]['checklist']) == 100
    assert c.patch(f"/api/tasks/{task['id']}", json={'is_submitted': True}).status_code == 200

def test_inspect_failure_cannot_delete_existing_container():
    class UnavailableInspect(DockerFake):
        def __call__(self, args):
            result = super().__call__(args)
            if args[0] == 'inspect':
                raise RuntimeError('inspect unavailable')
            if args[0] == 'run':
                raise RuntimeError('name already exists')
            return result
    docker = UnavailableInspect()
    with pytest.raises(RuntimeError):
        deploy('repo/image:new', 'new-commit', docker, lambda url, commit: True)
    assert not any(c[0] in ('rm', 'stop', 'run') for c in docker.commands)

def test_image_revision_mismatch_aborts_before_service_changes():
    class StaleImage(DockerFake):
        def __call__(self, args):
            result = super().__call__(args)
            return 'stale-commit' if args[:2] == ['image', 'inspect'] else result
    docker = StaleImage()
    with pytest.raises(RuntimeError, match='이미지'):
        deploy('repo/image:new', 'new-commit', docker, lambda url, commit: True)
    assert not any(c[0] == 'stop' for c in docker.commands)

def test_major_candidates_include_displayable_source_quotes():
    notice = 'HW6\n마감: 2026-12-10 23:59\n- PDF 제출'
    fields, _ = validate_extraction(notice, {'checklist': [{'value': 'PDF 제출', 'evidence_quote': '- PDF 제출'}]})
    assert fields['evidence']['checklist'] == ['- PDF 제출']
    fields = fallback_extract(notice)
    assert fields['evidence']['due_date'] in notice
    assert fields['evidence']['due_time'] in notice
    assert fields['evidence']['checklist'] == ['- PDF 제출']

def test_provider_does_not_force_model_specific_temperature():
    def handler(request):
        assert 'temperature' not in json.loads(request.content)
        return httpx.Response(200, json={'choices': [{'message': {'content': '{}'}}]})
    call = make_chatkhu_call('test-only', 'https://provider.invalid/v1', 'configured-model', httpx.MockTransport(handler))
    assert call('공지') == '{}'
