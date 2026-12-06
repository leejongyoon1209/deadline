"""작은 SQLite 저장소. 연결별 트랜잭션과 외래 키를 사용한다."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from app.domain.assignments import normalize_title, parse_deadline

class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            version = db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, 1):
                raise RuntimeError('지원하지 않는 DB 버전입니다.')
            db.executescript('''
            CREATE TABLE IF NOT EXISTS tasks (
              id INTEGER PRIMARY KEY, title TEXT NOT NULL CHECK(length(trim(title)) > 0),
              course TEXT, due_at_utc TEXT NOT NULL, due_kind TEXT NOT NULL,
              submission_method TEXT NOT NULL, is_submitted INTEGER NOT NULL DEFAULT 0,
              submitted_at_utc TEXT, source_notice TEXT NOT NULL DEFAULT '',
              created_at_utc TEXT NOT NULL, updated_at_utc TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS checklist_items (
              id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
              text TEXT NOT NULL, is_done INTEGER NOT NULL DEFAULT 0, position INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS task_deadlines ON tasks(due_at_utc, id);
            CREATE TABLE IF NOT EXISTS analysis_runs (
              id INTEGER PRIMARY KEY, source TEXT NOT NULL, calls INTEGER NOT NULL,
              failures INTEGER NOT NULL, excluded INTEGER NOT NULL, fallbacks INTEGER NOT NULL,
              created_at_utc TEXT NOT NULL);
            PRAGMA user_version=1;
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def get(self, task_id):
        with self.connect() as db:
            row = db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone()
            if row is None:
                raise KeyError(task_id)
            result = dict(row)
            result['is_submitted'] = bool(result['is_submitted'])
            result['checklist'] = [dict(i) for i in db.execute('SELECT * FROM checklist_items WHERE task_id=? ORDER BY position,id', (task_id,))]
            for item in result['checklist']:
                item['is_done'] = bool(item['is_done'])
            return result

    def list(self):
        with self.connect() as db:
            ids = [r[0] for r in db.execute('SELECT id FROM tasks')]
        return [self.get(task_id) for task_id in ids]

    def save(self, data, now, task_id=None, replace_checklist=True):
        title = normalize_title(data['title'])
        deadline = parse_deadline(data['due_date'], data['due_time'])
        items = [{**item, 'text': normalize_title(item['text'])} for item in data['checklist']]
        course = (data['course'] or '').strip() or None
        stamp = now.isoformat(timespec='microseconds')
        values = (title, course, deadline.due_at_utc.isoformat(timespec='microseconds'), deadline.due_kind,
                  data['submission_method'], int(data['is_submitted']), stamp if data['is_submitted'] else None,
                  data['source_notice'], stamp)
        with self.connect() as db:
            if task_id is None:
                task_id = db.execute('INSERT INTO tasks(title,course,due_at_utc,due_kind,submission_method,is_submitted,submitted_at_utc,source_notice,updated_at_utc,created_at_utc) VALUES(?,?,?,?,?,?,?,?,?,?)', (*values, stamp)).lastrowid
            else:
                db.execute('UPDATE tasks SET title=?,course=?,due_at_utc=?,due_kind=?,submission_method=?,is_submitted=?,submitted_at_utc=?,source_notice=?,updated_at_utc=? WHERE id=?', (*values, task_id))
            if replace_checklist:
                db.execute('DELETE FROM checklist_items WHERE task_id=?', (task_id,))
                db.executemany('INSERT INTO checklist_items(task_id,text,is_done,position) VALUES(?,?,?,?)',
                               [(task_id, item['text'], int(item['is_done']), i) for i, item in enumerate(items)])
        return self.get(task_id)

    def delete(self, task_id):
        self.get(task_id)
        with self.connect() as db:
            db.execute('DELETE FROM tasks WHERE id=?', (task_id,))

    def checklist(self, task_id, item_id=None, data=None, delete=False):
        self.get(task_id)
        with self.connect() as db:
            if item_id is None:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT count(*) FROM checklist_items WHERE task_id=?', (task_id,)).fetchone()[0] >= 100:
                    raise ValueError('체크리스트는 과제당 최대 100개입니다.')
                position = db.execute('SELECT COALESCE(MAX(position),-1)+1 FROM checklist_items WHERE task_id=?', (task_id,)).fetchone()[0]
                item_id = db.execute('INSERT INTO checklist_items(task_id,text,is_done,position) VALUES(?,?,?,?)',
                                     (task_id, normalize_title(data['text']), int(data['is_done']), position)).lastrowid
            else:
                item = db.execute('SELECT * FROM checklist_items WHERE task_id=? AND id=?', (task_id, item_id)).fetchone()
                if item is None:
                    raise KeyError(item_id)
                if delete:
                    db.execute('DELETE FROM checklist_items WHERE id=?', (item_id,))
                else:
                    db.execute('UPDATE checklist_items SET text=?,is_done=? WHERE id=?',
                               (normalize_title(data['text']), int(data['is_done']), item_id))
        return item_id

    def record_analysis(self, result, now):
        m = result['metrics']
        with self.connect() as db:
            return db.execute('INSERT INTO analysis_runs(source,calls,failures,excluded,fallbacks,created_at_utc) VALUES(?,?,?,?,?,?)',
                              (result['source'], m['calls'], m['failures'], m['excluded'], m['fallbacks'], now.isoformat())).lastrowid

    def statistics(self):
        with self.connect() as db:
            return dict(db.execute('SELECT count(*) AS analyses, COALESCE(sum(calls),0) AS calls, COALESCE(sum(failures),0) AS failures, COALESCE(sum(excluded),0) AS excluded, COALESCE(sum(fallbacks),0) AS fallbacks FROM analysis_runs').fetchone())

    def health(self):
        with self.connect() as db:
            db.execute('SELECT count(*) FROM tasks').fetchone()
            return db.execute('PRAGMA user_version').fetchone()[0]
