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


def test_puzzle_returns_dated_counts_even_with_undated_history():
    from types import SimpleNamespace
    from omedetou_admin.api import learning
    c=client()
    state={'units':['old','new'],'passed':['old:meaning','old:connection','new:meaning','new:connection'],
           'study_dates':{'2026-11-09':['new']},'study_dates_unknown_through':'2026-11-09'}
    with c.app.state.session_factory.begin() as db:
        user_id=db.scalar(select(LearningUser.id))
        db.add(ComprehensiveRound(user_id=user_id,book_title='Mixed',state=state))
    result=learning._puzzle_payload(SimpleNamespace(app=c.app),'2026-11',user_id)
    assert result['grammar_statistics_complete'] is False
    assert result['month_grammar_completed']==1
    assert next(row for row in result['calendar'] if row['day']==9)['grammar_completed']==1
    with c.app.state.session_factory() as db:
        assert db.scalar(select(ComprehensiveRound)).state==state


def test_puzzle_does_not_turn_missing_legacy_day_statistics_into_zero():
    from datetime import date
    from types import SimpleNamespace
    from omedetou_admin.api import learning
    from omedetou_admin.models import LearningDaySummary
    c = client()
    with c.app.state.session_factory.begin() as db:
        user_id = db.scalar(select(LearningUser.id))
        db.add(ComprehensiveRound(user_id=user_id, book_title='Legacy', state={
            'units': ['old'], 'passed': ['old:meaning', 'old:connection']}))
        db.add(LearningDaySummary(user_id=user_id, local_date=date(2026, 11, 5),
                                  completed_questions=30, qualified_by_count=True))
    result = learning._puzzle_payload(SimpleNamespace(app=c.app), '2026-11', user_id)
    assert result['month_grammar_completed'] is None
    assert result['calendar'][0]['grammar_completed'] is None


def test_puzzle_counts_a_multi_usage_grammar_only_when_all_usages_have_dated_completion():
    from omedetou_admin.api import learning
    c = client()
    state = {'units': ['a::0', 'a::1', 'b::0'],
             'grammar_keys': {'a::0': 'same-grammar', 'a::1': 'same-grammar', 'b::0': 'other-grammar'},
             'study_dates': {'2026-11-10': ['a::0'], '2026-11-11': ['a::1', 'b::0']}}
    with c.app.state.session_factory.begin() as db:
        user_id = db.scalar(select(LearningUser.id))
        db.add(ComprehensiveRound(user_id=user_id, book_title='Book', state=state))
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-11') == ({10: 0, 11: 2}, 2, True)
        assert db.scalar(select(ComprehensiveRound)).state == state


def test_puzzle_retains_dates_for_grammars_removed_from_current_round_and_separates_books():
    from omedetou_admin.api import learning
    c = client()
    with c.app.state.session_factory.begin() as db:
        user_id = db.scalar(select(LearningUser.id))
        for book in ('A', 'B'):
            db.add(ComprehensiveRound(user_id=user_id, book_title=book, state={
                'units': ['a'], 'study_dates': {'2026-11-11': ['a', 'removed']}}))
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-11') == ({11: 4}, 4, True)


def test_puzzle_waits_for_remaining_usage_and_assigns_cross_month_completion_to_final_day():
    from omedetou_admin.api import learning
    c = client()
    with c.app.state.session_factory.begin() as db:
        user_id = db.scalar(select(LearningUser.id))
        db.add(ComprehensiveRound(user_id=user_id, book_title='Book', state={
            'units': ['a::0', 'a::1'], 'grammar_keys': {'a::0': 'same', 'a::1': 'same'},
            'study_dates': {'2026-10-31': ['a::0']}}))
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-10') == ({31: 0}, 0, True)
    with c.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound))
        record.state = {**record.state, 'study_dates': {
            '2026-10-31': ['a::0'], '2026-11-01': ['a::1'], '2026-11-02': ['a::0', 'a::1'],
            '2026-12-01': ['a::0'], '2026-12-02': ['a::1']}}
    with c.app.state.session_factory() as db:
        assert learning._comprehensive_counts(db, user_id, '2026-10') == ({31: 0}, 0, True)
        assert learning._comprehensive_counts(db, user_id, '2026-11') == ({1: 1, 2: 1}, 1, True)
        assert learning._comprehensive_counts(db, user_id, '2026-12') == ({1: 0, 2: 1}, 1, True)
