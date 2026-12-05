"""주입 시각으로 상태·D-day·정렬·진행률을 검증한다."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import pytest
from app.domain.assignments import assignment_status, d_day, sort_assignments, checklist_progress

NOW = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)

@pytest.mark.parametrize(('remaining', 'submitted', 'expected'), [
    (timedelta(days=-1), True, 'completed'),
    (timedelta(days=10), True, 'completed'),
    (timedelta(microseconds=-1), False, 'overdue'),
    (timedelta(0), False, 'urgent'),
    (timedelta(hours=72), False, 'urgent'),
    (timedelta(hours=72, microseconds=1), False, 'active'),
])
def test_status_priority_and_boundaries(remaining, submitted, expected):
    assert assignment_status(NOW + remaining, submitted, NOW) == expected

@pytest.mark.parametrize(('days', 'expected'), [(-1, -1), (0, 0), (1, 1)])
def test_d_day_uses_calendar_dates(days, expected):
    assert d_day(NOW + timedelta(days=days), NOW) == expected

def test_d_day_uses_seoul_midnight_not_elapsed_hours():
    now = datetime(2026, 12, 6, 14, 59, tzinfo=timezone.utc)
    due = datetime(2026, 12, 7, 0, 1, tzinfo=ZoneInfo('Asia/Seoul'))
    assert d_day(due, now) == 1

def test_naive_current_time_is_rejected():
    with pytest.raises(ValueError):
        assignment_status(NOW, False, NOW.replace(tzinfo=None))
    with pytest.raises(ValueError):
        d_day(NOW, NOW.replace(tzinfo=None))

def test_sort_places_unfinished_earliest_first_without_mutating_input():
    tasks = [
        {'id': 1, 'due_at_utc': '2026-12-09', 'is_submitted': False},
        {'id': 2, 'due_at_utc': '2026-12-01', 'is_submitted': True},
        {'id': 4, 'due_at_utc': '2026-12-08', 'is_submitted': False},
        {'id': 3, 'due_at_utc': '2026-12-08', 'is_submitted': False},
    ]
    assert [t['id'] for t in sort_assignments(tasks)] == [3, 4, 1, 2]
    assert tasks[0]['id'] == 1
    assert sort_assignments([]) == []

@pytest.mark.parametrize(('states', 'expected'), [([], 0), ([True, False, False, False], 25), ([True, False, False], 33), ([True, True], 100)])
def test_checklist_progress(states, expected):
    assert checklist_progress([{'is_done': done} for done in states]) == expected

def test_completed_checklist_does_not_submit_assignment():
    assert checklist_progress([{'is_done': True}]) == 100
    assert assignment_status(NOW - timedelta(days=1), False, NOW) == 'overdue'
