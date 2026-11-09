from sqlalchemy import select

from omedetou_admin.models import ComprehensiveRound, LearningUser
from test_practice_api import client


def test_comprehensive_dates_count_once_per_day_and_month_and_survive_restart(monkeypatch):
    from omedetou_admin.api import comprehensive as api, learning
    c = client()
    c.app.include_router(api.router)
    monkeypatch.setattr(api, 'manifest', lambda request, title: (['a'], {'a': 'exercise'}))
    monkeypatch.setattr(api.time, 'time', lambda: 1793894400)  # 2026-11-06 00:00 Shanghai
    state = c.post('/api/learning/comprehensive/start', json={'book_title': 'Book'}).json()
    for kind in ('card', 'meaning', 'connection'):
        state = c.post('/api/learning/comprehensive/answer', json={'book_title': 'Book', 'version': state['version'], 'unit': 'a', 'kind': kind, 'correct': True}).json()
    with c.app.state.session_factory() as db:
        user_id = db.scalar(select(LearningUser.id))
        record = db.scalar(select(ComprehensiveRound))
        assert record.state['study_dates'] == {'2026-11-06': ['a']}
        days, month, complete = learning._comprehensive_counts(db, user_id, '2026-11')
        assert days == {6: 1} and month == 1 and complete
    state = c.post('/api/learning/comprehensive/start', json={'book_title': 'Book', 'restart': True}).json()
    for kind in ('card', 'meaning', 'connection'):
        state = c.post('/api/learning/comprehensive/answer', json={'book_title': 'Book', 'version': state['version'], 'unit': 'a', 'kind': kind, 'correct': True}).json()
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-11') == ({6: 1}, 1, True)
        assert learning._comprehensive_counts(db, 'other-user', '2026-11') == ({}, 0, True)
        assert learning._comprehensive_counts(db, user_id, '2026-10') == ({}, 0, True)


def test_undated_legacy_completions_are_reported_as_incomplete_not_assigned_a_date():
    from omedetou_admin.api import learning
    c = client()
    with c.app.state.session_factory.begin() as db:
        user_id = db.scalar(select(LearningUser.id))
        db.add(ComprehensiveRound(user_id=user_id, book_title='Legacy', state={'units': ['a'], 'passed': ['a:meaning', 'a:connection']}))
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-11') == ({}, 0, False)
    with c.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound))
        record.state = {**record.state, 'study_dates': {'2026-11-06': ['a']}, 'study_dates_unknown_through': '2026-11-06'}
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-11') == ({6: 1}, 1, False)
        assert learning._comprehensive_counts(db, user_id, '2026-12') == ({}, 0, True)
