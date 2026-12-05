"""임시 SQLite와 프로세스 내부 클라이언트만 사용하는 서비스 수용 검사."""
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app.main import create_app

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)

def client(path, provider=None):
    return TestClient(create_app(path, provider=provider, clock=lambda: NOW))

def task(**changes):
    return {'title': 'HW6', 'course': '오픈소스', 'due_date': '2026-12-10',
            'checklist': [{'text': '보고서'}], **changes}

def test_crud_persistence_and_course(tmp_path):
    path = tmp_path / 'deadline.sqlite3'
    c = client(path)
    created = c.post('/api/tasks', json=task())
    assert created.status_code == 201
    item = created.json()
    assert item['course'] == '오픈소스' and item['progress'] == 0
    other = client(path)
    assert other.get('/api/tasks').json()[0]['id'] == item['id']
    updated = c.patch(f"/api/tasks/{item['id']}", json={'title': '수정', 'course': None})
    assert updated.status_code == 200 and updated.json()['course'] is None
    assert c.delete(f"/api/tasks/{item['id']}").status_code == 204
    assert c.get('/api/tasks').json() == []

def test_invalid_create_and_update_do_not_change_data(tmp_path):
    c = client(tmp_path / 'db.sqlite3')
    assert c.post('/api/tasks', json=task(title=' ')).status_code == 422
    assert c.post('/api/tasks', json=task(due_date='2026-02-29')).status_code == 422
    item = c.post('/api/tasks', json=task()).json()
    assert c.patch(f"/api/tasks/{item['id']}", json={'title': ''}).status_code == 422
    assert c.get('/api/tasks').json()[0]['title'] == 'HW6'

def test_checklist_ownership_progress_and_submission(tmp_path):
    c = client(tmp_path / 'db.sqlite3')
    a = c.post('/api/tasks', json=task(due_date='2026-01-01')).json()
    b = c.post('/api/tasks', json=task()).json()
    item_id = a['checklist'][0]['id']
    assert c.patch(f"/api/tasks/{b['id']}/checklist/{item_id}", json={'is_done': True}).status_code == 404
    result = c.patch(f"/api/tasks/{a['id']}/checklist/{item_id}", json={'is_done': True})
    assert result.status_code == 200
    refreshed = c.get('/api/tasks').json()[0]
    assert refreshed['progress'] == 100 and refreshed['status'] == 'overdue'
    done = c.patch(f"/api/tasks/{a['id']}", json={'is_submitted': True}).json()
    assert done['status'] == 'completed'
    new = c.post(f"/api/tasks/{a['id']}/checklist", json={'text': '코드'}).json()
    assert c.delete(f"/api/tasks/{a['id']}/checklist/{new['id']}").status_code == 204

def test_analysis_never_registers_and_statistics_persist(tmp_path):
    path = tmp_path / 'db.sqlite3'
    c = client(path)
    result = c.post('/api/extractions', json={'notice': '보고서\n마감 2026-12-10\n- PDF 제출'})
    assert result.status_code == 200 and result.json()['source'] == 'fallback'
    assert c.get('/api/tasks').json() == []
    stats = client(path).get('/api/statistics').json()
    assert stats['fallbacks'] == 1 and stats['calls'] == 0

def test_health_reports_database_and_version(tmp_path, monkeypatch):
    monkeypatch.setenv('DEPLOYED_COMMIT', 'test-commit')
    c = client(tmp_path / 'db.sqlite3')
    response = c.get('/health')
    assert response.status_code == 200
    assert response.json()['commit'] == 'test-commit' and response.json()['database'] == 'ok'

def test_cross_origin_mutation_and_invalid_host_are_rejected(tmp_path):
    c = client(tmp_path / 'db.sqlite3')
    assert c.post('/api/tasks', json=task(), headers={'Origin': 'https://evil.invalid'}).status_code == 403
    assert c.get('/api/tasks', headers={'Host': 'evil.invalid'}).status_code == 400
