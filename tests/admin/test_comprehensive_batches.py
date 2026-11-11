from datetime import datetime
from sqlalchemy import select
from test_practice_api import client
from omedetou_admin.api import comprehensive as api
from omedetou_admin.models import ComprehensiveRound, Textbook, UserTextbookPlan, UserWrongAnswer, LearningUser


def setup(monkeypatch, goal=1):
    cards = [
        {'id': 'a', 'source': {'book_title': 'Book'}, 'content': {'grammar': '～文法 A', 'usages': [{'meaning': '一'}, {'meaning': '二'}]}},
        {'id': 'b', 'source': {'book_title': 'Book'}, 'content': {'grammar': '文法A', 'usages': [{'meaning': '三'}]}},
        {'id': 'c', 'source': {'book_title': 'Book'}, 'content': {'grammar': '文法B', 'usages': [{'meaning': '四'}]}},
        {'id': 'd', 'source': {'book_title': 'Book'}, 'content': {'grammar': '文法C', 'usages': [{'meaning': '五'}]}},
    ]
    units = [f"{card['id']}::{i}" for card in cards for i, usage in enumerate(card['content']['usages'])]
    monkeypatch.setattr(api, 'learning_cards', lambda request: {'cards': cards})
    monkeypatch.setattr(api, 'manifest', lambda request, title: (units, {u: 'e-'+u for u in units}))
    c = client(); c.app.include_router(api.router)
    with c.app.state.session_factory.begin() as db:
        record = db.scalar(select(LearningUser))
        db.add(Textbook(id='book', title='Book', scope_title='Book')); db.flush()
        db.add(UserTextbookPlan(user_id=record.id, textbook_id='book', daily_goal=goal))
    return c


def start(c, **fields):
    response = c.post('/api/learning/comprehensive/start', json={'book_title': 'Book', **fields})
    assert response.status_code == 200, response.text
    return response.json()


def answer(c, s, correct=True):
    response = c.post('/api/learning/comprehensive/answer', json={
        'book_title':'Book', 'version':s['version'], 'unit':s['task']['unit'],
        'kind':s['task']['kind'], 'correct':correct, 'group_meanings':True})
    assert response.status_code == 200, response.text
    return response.json()


def finish_batch(c, s):
    for _ in range(30):
        if not s['task']: return s
        s = answer(c, s)
    raise AssertionError('batch did not finish')


def test_daily_batches_count_grammars_and_explicit_extra_keeps_round(monkeypatch):
    c = setup(monkeypatch)
    s = start(c, new_batch=True)
    assert s['grammar_total'] == 3 and s['total'] == 5
    assert s['batch_total'] == 1 and s['daily_goal'] == 1
    s = finish_batch(c, s)
    assert s['batch_finished'] and not s['finished'] and s['task'] is None
    assert s['completed'] == 3 and s['grammar_completed'] == 1 and s['grammar_remaining'] == 2
    assert s['daily_completed'] == 1 and s['daily_goal_reached']
    # Recovery/retry resumes the completed batch. Only a new user entry adds work.
    resumed = start(c)
    assert resumed['batch_finished'] and resumed['version'] == s['version']
    extra = start(c, new_batch=True)
    assert extra['round'] == s['round'] == 1 and extra['batch_total'] == 1
    assert extra['task']['unit'] == 'c::0' and extra['completed'] == 3
    extra = finish_batch(c, extra)
    assert extra['grammar_completed'] == 2 and extra['daily_completed'] == 2
    last = finish_batch(c, start(c, new_batch=True))
    assert last['round_finished'] and last['batch_finished'] and last['finished']
    assert last['daily_completed'] == 3


def test_comprehensive_mistakes_deduplicate_grammar_stages_usages_and_requests(monkeypatch):
    c = setup(monkeypatch)
    s = start(c, new_batch=True)
    failures = []
    while s['task']:
        if s['task']['kind'] != 'card':
            body = {'book_title':'Book', 'version':s['version'], 'unit':s['task']['unit'], 'kind':s['task']['kind'], 'correct':False}
            s = answer(c, s, False)
            assert c.post('/api/learning/comprehensive/answer', json=body).status_code == 409
            s = answer(c, s, False)
            failures.append(s['task']['unit'])
        s = answer(c, s)
    assert {'a::0', 'a::1', 'b::0'} <= set(failures)
    with c.app.state.session_factory() as db:
        rows = list(db.scalars(select(UserWrongAnswer)))
        assert len(rows) == 1 and rows[0].wrong_count == 1
        assert rows[0].card_id == 'a' and rows[0].usage_index == 0
        assert len(db.scalar(select(ComprehensiveRound)).state['wrong_grammars']) == 1
    from omedetou_admin.api import grammar_library
    monkeypatch.setattr(grammar_library, 'learning_cards', api.learning_cards)
    monkeypatch.setattr(grammar_library, 'learning_connection_exercises', lambda request: {'exercises': []})
    c.app.include_router(grammar_library.router)
    items = c.get('/api/learning/grammar-library', params={'book_title':'Book'}).json()['items']
    assert sum(item['wrong_count'] for item in items) == 1
    assert next(item for item in items if item['card_id'] == 'a')['wrong_count'] == 1
    s = finish_batch(c, start(c, new_batch=True))
    s = finish_batch(c, start(c, new_batch=True))
    s = start(c, restart=True, new_batch=True)
    while s['task']['kind'] == 'card': s = answer(c, s)
    s = answer(c, s, False)
    with c.app.state.session_factory() as db:
        assert db.scalar(select(UserWrongAnswer).where(UserWrongAnswer.card_id == 'a')).wrong_count == 2


def test_new_day_resets_target_without_resetting_passes_or_dates(monkeypatch):
    c = setup(monkeypatch, goal=2)
    s = start(c, new_batch=True)
    # Finish first grammar, then leave the second in progress.
    while s['grammar_completed'] < 1: s = answer(c, s)
    with c.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound))
        old = dict(record.state)
        old['daily_progress'] = {**old['daily_progress'], 'date':'2000-01-01'}
        old['daily_batch'] = {**old['daily_batch'], 'date':'2000-01-01'}
        old['study_dates'] = {'2000-01-01':['a::0','a::1','b::0']}
        record.state = old
    today = start(c, new_batch=True)
    assert today['daily_completed'] == 0 and today['batch_total'] == 2
    assert today['completed'] == 3 and today['round'] == 1
    with c.app.state.session_factory() as db:
        assert db.scalar(select(ComprehensiveRound)).state['study_dates']['2000-01-01'] == ['a::0','a::1','b::0']


def test_card_swipe_is_not_a_wrong_answer_and_unavailable_empty_batch_is_not_finished(monkeypatch):
    c = setup(monkeypatch)
    s = start(c, new_batch=True)
    assert s['task']['kind'] == 'card'
    s = answer(c, s, False)
    assert s['task']['kind'] == 'meaning'
    with c.app.state.session_factory() as db:
        assert db.scalar(select(UserWrongAnswer)) is None
        assert not db.scalar(select(ComprehensiveRound)).state.get('wrong_grammars')
    monkeypatch.setattr(api, 'manifest', lambda request, title: (['unavailable'], {}))
    frozen = c.post('/api/learning/comprehensive/start', json={'book_title':'Other'}).json()
    assert frozen['task'] is None and not frozen['finished'] and not frozen['batch_finished']

def test_short_final_day_caps_goal_and_retains_it_after_each_answer(monkeypatch):
    c = setup(monkeypatch, goal=50)
    s = start(c, new_batch=True)
    assert s['daily_goal'] == 3 and s['daily_plan_goal'] == 50 and s['batch_total'] == 3
    while s['task']:
        s = answer(c, s)
        assert s['daily_goal'] == 3
    assert s['daily_completed'] == 3 and s['daily_goal_reached']


def test_midround_short_final_day_uses_completion_baseline(monkeypatch):
    c = setup(monkeypatch, goal=1)
    s = finish_batch(c, start(c, new_batch=True))
    with c.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound))
        state = dict(record.state)
        state['daily_progress'] = {'date': '2000-01-01', 'baseline': [], 'completed': []}
        state['daily_batch'] = {**state['daily_batch'], 'date':'2000-01-01'}
        state['study_dates'] = {'2000-01-01':['a::0','a::1','b::0']}
        record.state = state
        db.get(UserTextbookPlan, (record.user_id,'book')).daily_goal = 50
    s = start(c, new_batch=True)
    assert s['daily_goal'] == 2 and s['batch_total'] == 2 and s['daily_completed'] == 0
    s = finish_batch(c, s)
    assert s['daily_completed'] == s['daily_goal'] == 2 and s['daily_goal_reached']
