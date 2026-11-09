from omedetou_admin.comprehensive import create_round, current_task, advance_round, completed_units, round_finished

def step(s, correct=True, now=100):
    return advance_round(s, current_task(s, now), correct, now)

def test_card_precedes_meaning_then_connection_and_wrong_retries_only_failed_task():
    for correct in (True, False):
        s = create_round(['a'])
        assert current_task(s, 100)['kind'] == 'card'
        s = step(s)
        assert current_task(s, 100)['kind'] == 'meaning'
        s = step(s, correct)
        assert current_task(s, 100)['kind'] == 'connection'
        s = step(s)
        assert completed_units(s) == int(correct)
        if not correct:
            assert current_task(s, 100)['kind'] == 'meaning'
            s = step(s)
        assert round_finished(s)


def test_wrong_connection_moves_to_tail_without_waiting():
    s = create_round(['a', 'b', 'c', 'd'])
    s = step(step(step(s)), False)
    assert current_task(s, 100)['unit'] == 'b'
    assert current_task(s, 100)['kind'] == 'card'
    for _ in range(9): s = step(s)
    assert completed_units(s) == 3
    assert current_task(s, 100)['unit'] == 'a'
    s = step(s)
    assert completed_units(s) == 4


def test_resumed_legacy_retry_ignores_old_time_and_gap_gates():
    s = create_round(['a'])
    s['queue'][0].update(due=9999, after=999)
    assert current_task(s, 100)['kind'] == 'card'
    s = step(s)
    s = step(s, False)
    s = step(s)
    assert current_task(s, 100)['kind'] == 'meaning'

def test_api_saves_resume_conflicts_and_isolates_users(monkeypatch):
    from test_practice_api import client
    from omedetou_admin.api import comprehensive as api
    from learning_auth import authenticate
    from fastapi.testclient import TestClient
    monkeypatch.setattr(api, 'manifest', lambda request, title: (['a', 'ungraded'], {'a':'exercise'}))
    c = client(); c.app.include_router(api.router)
    s = c.post('/api/learning/comprehensive/start', json={'book_title':'Book'}).json()
    assert s['total'] == 2 and s['missing'] == 1
    body={'book_title':'Book','version':s['version'],'unit':'a','kind':'card','correct':True}
    saved=c.post('/api/learning/comprehensive/answer',json=body)
    assert saved.status_code == 200 and saved.json()['task']['kind']=='meaning'
    assert c.post('/api/learning/comprehensive/answer',json=body).status_code==409
    resumed=c.post('/api/learning/comprehensive/start',json={'book_title':'Book'}).json()
    assert resumed['task']['kind']=='meaning'
    other=TestClient(c.app); authenticate(other,'other-comprehensive')
    assert other.post('/api/learning/comprehensive/answer',json=body).status_code==404
    assert c.post('/api/learning/comprehensive/start',json={'book_title':'Book','restart':True}).status_code==409


def test_private_append_extends_finished_round_without_relearning_old_units(monkeypatch):
    from test_practice_api import client
    from omedetou_admin.api import comprehensive as api
    from omedetou_admin.models import ComprehensiveRound, Textbook, TextbookUploadAttempt
    from sqlalchemy import select
    monkeypatch.setattr(api,'manifest',lambda request,title:(['a'],{'a':'exercise'}))
    c=client();c.app.include_router(api.router)
    state=c.post('/api/learning/comprehensive/start',json={'book_title':'Book'}).json()
    for kind in ('card','meaning','connection'):
        state=c.post('/api/learning/comprehensive/answer',json={'book_title':'Book','version':state['version'],'unit':'a','kind':kind,'correct':True}).json()
    with c.app.state.session_factory.begin() as db:
        record=db.scalar(select(ComprehensiveRound))
        db.add(Textbook(id='personal',title='持续经营',scope_title='Book',owner_user_id=record.user_id));db.flush()
        db.add(TextbookUploadAttempt(id='append',owner_user_id=record.user_id,textbook_id='personal',textbook_name='持续经营',files=[],status='accepted',stage='append_queued'))
    monkeypatch.setattr(api,'manifest',lambda request,title:(['a','new'],{'a':'exercise','new':'new-exercise'}))
    updated=c.post('/api/learning/comprehensive/start',json={'book_title':'Book'}).json()
    assert updated['round']==1 and updated['completed']==1 and updated['total']==2
    assert not updated['finished'] and updated['task']['unit']=='new'

def test_full_round_restart_and_clear_are_independent_of_auxiliary_sessions(monkeypatch):
    from test_practice_api import client
    from omedetou_admin.api import comprehensive as api
    from omedetou_admin.models import ComprehensiveRound, PracticeSession
    from omedetou_admin.account_service import AccountService
    from sqlalchemy import select
    monkeypatch.setattr(api, 'manifest', lambda request, title: (['a'], {'a':'exercise'}))
    c = client(); c.app.include_router(api.router)
    s = c.post('/api/learning/comprehensive/start',json={'book_title':'Book'}).json()
    for kind in ('card','meaning','connection'):
        s = c.post('/api/learning/comprehensive/answer', json={'book_title':'Book','version':s['version'],'unit':'a','kind':kind,'correct':True}).json()
    assert s['finished'] and s['completed']==1
    monkeypatch.setattr(api, 'manifest', lambda request, title: (['a','new-unit'], {'a':'exercise'}))
    frozen = c.post('/api/learning/comprehensive/start',json={'book_title':'Book'}).json()
    assert frozen['total']==1 and frozen['finished']
    with c.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound))
        assert AccountService._summary(db, record.user_id)['memorized_grammar_count'] == 1
    s = c.post('/api/learning/comprehensive/start',json={'book_title':'Book','restart':True}).json()
    assert s['round']==2 and s['completed']==0 and s['task']['kind']=='card' and s['total']==2
    with c.app.state.session_factory.begin() as db:
        record=db.scalar(select(ComprehensiveRound))
        assert AccountService._summary(db, record.user_id)['memorized_grammar_count'] == 1
        assert db.scalar(select(PracticeSession)) is None
        AccountService._delete_practice(db,record.user_id)
        assert db.scalar(select(ComprehensiveRound)) is None


def test_legacy_post_meaning_card_finishes_without_losing_progress():
    s = create_round(['a', 'b'])
    s.pop('introduced', None)
    s['queue'] = [s['queue'][1]]
    s['card'] = 'a'
    s['passed'] = ['a:meaning']
    s = step(s)
    assert current_task(s, 100)['kind'] == 'connection'
    s = step(s)
    assert completed_units(s) == 1
    assert current_task(s, 100) == {'unit': 'b', 'kind': 'card'}
