"""FastAPI 애플리케이션 팩토리. import만으로 DB를 만들지 않는다."""
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import os
import sqlite3
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from app.adapters.sqlite import Store
from app.adapters.chatkhu import make_chatkhu_call
from app.domain.assignments import assignment_status, d_day, sort_assignments, checklist_progress
from app.domain.extraction import analyze_notice

class ChecklistInput(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')
    text: str = Field(min_length=1, max_length=1000)
    is_done: bool = False

class TaskInput(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')
    title: str = Field(min_length=1, max_length=200)
    course: str | None = Field(default=None, max_length=100)
    due_date: str
    due_time: str | None = None
    submission_method: str = Field(default='', max_length=2000)
    is_submitted: bool = False
    checklist: list[ChecklistInput] = Field(default_factory=list, max_length=100)
    source_notice: str = Field(default='', max_length=20000)

class NoticeInput(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')
    notice: str = Field(min_length=1, max_length=20000)

_ENV = object()

def create_app(db_path=None, provider=_ENV, clock=None):
    store = Store(db_path or os.getenv('DATABASE_PATH', 'data/deadline.sqlite3'))
    clock = clock or (lambda: datetime.now(timezone.utc))
    if provider is _ENV:
        provider = make_chatkhu_call(os.getenv('FACTCHAT_API_KEY', ''), os.getenv('CHATKHU_BASE_URL', ''), os.getenv('CHATKHU_MODEL', ''))
    app = FastAPI(title='DEADLINE', docs_url=None, redoc_url=None)
    app.state.store = store
    commit = os.getenv('DEPLOYED_COMMIT', 'local-unverified')
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['localhost', '127.0.0.1', 'testserver'])

    @app.middleware('http')
    async def local_boundary(request: Request, call_next):
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            origin = request.headers.get('origin')
            if origin and origin != f'{request.url.scheme}://{request.headers.get("host")}':
                return JSONResponse({'detail': '다른 출처의 변경 요청은 허용하지 않습니다.'}, status_code=403)
            if request.method != 'DELETE' and request.headers.get('content-type', '').split(';')[0].strip() != 'application/json':
                return JSONResponse({'detail': 'JSON 요청이 필요합니다.'}, status_code=415)
        response = await call_next(request)
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    @app.exception_handler(ValueError)
    async def invalid(request, exc):
        return JSONResponse({'detail': '입력값을 확인하세요.' if isinstance(exc, ValidationError) else str(exc)}, status_code=422)

    @app.exception_handler(KeyError)
    async def missing(request, exc):
        return JSONResponse({'detail': '항목을 찾을 수 없습니다.'}, status_code=404)

    @app.exception_handler(sqlite3.Error)
    async def storage_error(request, exc):
        return JSONResponse({'detail': '저장소를 사용할 수 없습니다.'}, status_code=503)

    def present(item, now):
        due = datetime.fromisoformat(item['due_at_utc'])
        local = due.astimezone(ZoneInfo('Asia/Seoul'))
        return {**item, 'due_date': local.date().isoformat(),
                'due_time': local.strftime('%H:%M:%S') if item['due_kind'] == 'datetime' else None,
                'status': assignment_status(due, item['is_submitted'], now),
                'd_day': d_day(due, now), 'progress': checklist_progress(item['checklist'])}

    @app.get('/api/tasks')
    def list_tasks():
        now = clock()
        return [present(item, now) for item in sort_assignments(store.list())]

    @app.post('/api/tasks', status_code=201)
    def create_task(data: TaskInput):
        now = clock()
        return present(store.save(data.model_dump(), now), now)

    @app.patch('/api/tasks/{task_id}')
    def update_task(task_id: int, changes: dict):
        now = clock()
        item = present(store.get(task_id), now)
        base = {key: item[key] for key in TaskInput.model_fields}
        base['checklist'] = [{'text': i['text'], 'is_done': i['is_done']} for i in item['checklist']]
        data = TaskInput.model_validate({**base, **changes})
        return present(store.save(data.model_dump(), now, task_id, 'checklist' in changes), now)

    @app.delete('/api/tasks/{task_id}', status_code=204)
    def delete_task(task_id: int):
        store.delete(task_id)
        return Response(status_code=204)

    @app.post('/api/tasks/{task_id}/checklist', status_code=201)
    def add_item(task_id: int, data: ChecklistInput):
        item_id = store.checklist(task_id, data=data.model_dump())
        return next(i for i in store.get(task_id)['checklist'] if i['id'] == item_id)

    @app.patch('/api/tasks/{task_id}/checklist/{item_id}')
    def update_item(task_id: int, item_id: int, changes: dict):
        existing = next((i for i in store.get(task_id)['checklist'] if i['id'] == item_id), None)
        if existing is None:
            raise KeyError(item_id)
        data = ChecklistInput.model_validate({**{k: existing[k] for k in ('text', 'is_done')}, **changes})
        store.checklist(task_id, item_id, data.model_dump())
        return present(store.get(task_id), clock())

    @app.delete('/api/tasks/{task_id}/checklist/{item_id}', status_code=204)
    def delete_item(task_id: int, item_id: int):
        store.checklist(task_id, item_id, delete=True)
        return Response(status_code=204)

    @app.post('/api/extractions')
    def extract(data: NoticeInput):
        if not data.notice.strip():
            raise ValueError('공지 내용을 입력하세요.')
        result = analyze_notice(data.notice, provider)
        result['analysis_id'] = store.record_analysis(result, clock())
        return result

    @app.get('/api/statistics')
    def statistics():
        return {**store.statistics(), 'provider_configured': provider is not None}

    @app.get('/health')
    def health():
        try:
            version = store.health()
            return {'status': 'ok', 'database': 'ok', 'schema': version, 'commit': commit}
        except sqlite3.Error:
            return JSONResponse({'status': 'error', 'database': 'unavailable', 'commit': commit}, status_code=503)

    static = Path(__file__).parent / 'static'
    app.mount('/static', StaticFiles(directory=static), name='static')
    @app.get('/')
    def index():
        return FileResponse(static / 'index.html')
    return app
