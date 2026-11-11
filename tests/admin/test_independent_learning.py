import copy
from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, GrammarRelease, ComprehensiveRound
from omedetou_admin.comprehensive import memorized_unit_ids
from learning_auth import authenticate
from test_card_disposition import seed


def test_publish_card_and_meaning_with_title_audio_without_connection_then_complete_round(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        draft['content']['usages'][0]['connection']=None
        draft['content']['usages'][0]['example']={'ja':None,'zh':None,'reading':None,'highlights':[]}
        saved=client.put(f'/api/cards/{ident}/draft',json={'payload':draft,'expected_version':version}).json()
        result=client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':saved['version_number'],'learning_modes':['cards','meaning'],'exam_frequency':{'count':10,'source_note':'测试统计'}})
        assert result.status_code==200,result.text
        authenticate(client)
        cards=client.get('/api/learning/cards').json()['cards']
        assert cards[0]['source']['exam_frequency']['count']==10
        assert client.get('/api/learning/connection-exercises').json()['exercises']==[]
        scope=cards[0]['source'].get('book_title') or cards[0]['source']['display']
        state=client.post('/api/learning/comprehensive/start',json={'book_title':scope}).json()
        assert state['missing']==0 and state['task']['kind']=='card',state
        for kind,correct in [('card',False),('meaning',False),('meaning',True)]:
            state=client.post('/api/learning/comprehensive/answer',json={'book_title':scope,'version':state['version'],'unit':f'{ident}::0','kind':kind,'correct':correct}).json()
        assert state['finished'] and state['completed']==1,state
        with app.state.session_factory() as db:
            record=db.scalar(select(ComprehensiveRound))
            assert f'{ident}::0' in memorized_unit_ids(record.state)
            assert record.state['study_dates']


def test_failed_selected_type_and_invalid_frequency_roll_back_policy(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        result=client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':version,'learning_modes':['cards'],'exam_frequency':{'count':-1}})
        assert result.status_code==409,result.text
        with app.state.session_factory() as db:
            assert db.get(Card,ident).version_number==version
            assert db.get(Card,ident).draft_payload==draft


def test_bulk_profile_endpoint_publishes_without_starting_generators(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,_=seed(app)
        response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/workflow-action',json={'action':'publish_cards_only','expected_version':version})
        assert response.status_code==200,response.text
        assert response.json()['item']['total_stages']==2
        assert response.json()['item']['stages'][1]['status']=='not_applicable'
        authenticate(client)
        payload=client.get('/api/learning/cards').json()['cards'][0]
        scope=payload['source'].get('book_title') or payload['source']['display']
        state=client.post('/api/learning/comprehensive/start',json={'book_title':scope}).json()
        assert state['task']['kind']=='card'
        done=client.post('/api/learning/comprehensive/answer',json={'book_title':scope,'version':state['version'],'unit':f'{ident}::0','kind':'card','correct':False}).json()
        assert done['finished'] and done['completed']==1
