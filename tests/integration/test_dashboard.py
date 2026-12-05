"""대시보드 진입과 외부 리소스 없는 기본 화면 계약."""
from fastapi.testclient import TestClient
from app.main import create_app

def test_dashboard_and_local_assets_are_served(tmp_path):
    c = TestClient(create_app(tmp_path / 'db.sqlite3', provider=None))
    page = c.get('/')
    assert page.status_code == 200
    assert 'DEADLINE' in page.text and 'id="notice"' in page.text
    assert 'id="task-form"' in page.text and 'id="course"' in page.text
    assert c.get('/static/styles.css').status_code == 200
    assert c.get('/static/app.js').status_code == 200
    assert "frame-ancestors 'none'" in page.headers['content-security-policy']
