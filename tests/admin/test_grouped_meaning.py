import pytest
from omedetou_admin.comprehensive import create_round,advance_round,current_task
from omedetou_admin.grammar_groups import meaning_groups,apply_group_meaning


def test_group_correct_meaning_keeps_all_connection_tasks_and_other_cards():
    units=['a::0','a::1']
    state=create_round(units);state['requirements']={unit:['card','meaning','connection'] for unit in units}
    state['queue']=[{'unit':'a::0','kind':'meaning','due':0,'after':0},{'unit':'a::1','kind':'card','due':0,'after':0}]
    state['introduced']=['a::0'];state['passed']=['a::0:card']
    next_state=advance_round(state,current_task(state,0),True,0)
    apply_group_meaning(next_state,'a::0',{'a::0':units})
    assert 'a::1:meaning' in next_state['passed']
    assert 'a::1:card' not in next_state['passed']
    assert 'a::0:connection' not in next_state['passed']
    assert [task['kind'] for task in next_state['queue']]==['connection','card']


def test_grouping_excludes_other_books_and_disabled_meaning():
    def card(ident,book,modes):return {'id':ident,'source':{'book_title':book,'learning_modes':modes},'content':{'grammar':'～ている','usages':[{'meaning':'进行'},{'meaning':'状态'}]}}
    grouped=meaning_groups([card('a','甲',['meaning']),card('b','乙',['meaning']),card('c','甲',['cards'])])
    assert grouped['a::0']==['a::0','a::1']
    assert 'c::0' not in grouped
    assert grouped['b::0']==['b::0','b::1']



@pytest.mark.parametrize('card_stage',[True,False])
def test_comprehensive_group_answer_once_preserves_usage_cards_and_dates(runtime_root,monkeypatch,card_stage):
    from fastapi.testclient import TestClient
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    from omedetou_admin.api import comprehensive as api
    from omedetou_admin.models import ComprehensiveRound
    from sqlalchemy import select
    from learning_auth import authenticate
    app=create_app(Settings.from_env(runtime_root))
    cards=[{'id':'card_group','source':{'book_title':'教材','learning_modes':['cards','meaning'] if card_stage else ['meaning']},'content':{'grammar':'～ている','usages':[{'meaning':'进行'},{'meaning':'状态'}]}}]
    monkeypatch.setattr(api,'learning_cards',lambda request:{'cards':cards})
    monkeypatch.setattr(api,'learning_connection_exercises',lambda request:{'exercises':[]})
    with TestClient(app) as client:
        authenticate(client)
        state=client.post('/api/learning/comprehensive/start',json={'book_title':'教材'}).json()
        def answer(correct):
            nonlocal state
            response=client.post('/api/learning/comprehensive/answer',json={'book_title':'教材','version':state['version'],'unit':state['task']['unit'],'kind':state['task']['kind'],'correct':correct,'group_meanings':True})
            assert response.status_code==200,response.text
            state=response.json()
        if card_stage:
            assert state['task']['kind']=='card'
            answer(False)
        assert state['task']['kind']=='meaning'
        answer(False);assert state['task']['kind']=='meaning' and state['completed']==0
        answer(True)
        if card_stage:
            assert state['task']=={'unit':'card_group::1','kind':'card','due':0,'after':0}
            assert not state['finished']
            state=client.post('/api/learning/comprehensive/start',json={'book_title':'教材'}).json()
            assert state['task']['kind']=='card'
            answer(False)
        assert state['finished'] and state['completed']==2
        with app.state.session_factory() as db:
            record=db.scalar(select(ComprehensiveRound))
            assert record.state['number']==1
            assert len(record.state['study_dates'])==1
            assert set(next(iter(record.state['study_dates'].values())))=={'card_group::0','card_group::1'}


def test_grouped_legacy_round_keeps_connection_and_card_for_each_usage():
    state=create_round(['a::0','a::1']);state['introduced']=['a::0']
    state=advance_round(state,current_task(state,0),True,0)
    apply_group_meaning(state,'a::0',{'a::0':['a::0','a::1']})
    assert current_task(state,0)['kind']=='connection'
    state=advance_round(state,current_task(state,0),True,0)
    assert current_task(state,0)=={'unit':'a::1','kind':'card'}
    state=advance_round(state,current_task(state,0),False,0)
    assert current_task(state,0)['kind']=='connection'
