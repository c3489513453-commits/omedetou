import copy
from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card,GrammarRelease,ConnectionGenerationJob,AudioJob
from test_card_disposition import seed


def test_mode_settings_are_saved_without_generation_or_changing_live_learning(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,_=seed(app)
        published=client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':version})
        assert published.status_code==200,published.text
        with app.state.session_factory() as db:
            card=db.get(Card,ident);version=card.version_number
            before=copy.deepcopy(db.get(GrammarRelease,ident).live_snapshot)
            previous_jobs=list(db.scalars(select(ConnectionGenerationJob.id)))
        endpoint=f'/api/textbooks/workflow-book/cards/{ident}/learning-modes'
        result=client.put(endpoint,json={'expected_version':version,'learning_modes':['cards','meaning']})
        assert result.status_code==200,result.text
        item=result.json()['item'];assert item['learning_modes']==['cards','meaning','title_audio','example_audio']
        assert item['version_number']>version
        with app.state.session_factory() as db:
            assert db.get(GrammarRelease,ident).live_snapshot==before
            assert list(db.scalars(select(ConnectionGenerationJob.id)))==previous_jobs
            assert list(db.scalars(select(AudioJob)))==[]
        stale=client.put(endpoint,json={'expected_version':version,'learning_modes':['cards']})
        assert stale.status_code==409
        result=client.post(f'/api/textbooks/workflow-book/cards/{ident}/workflow-action',json={'expected_version':item['version_number'],'action':'publish_selected'})
        assert result.status_code==200,result.text
        with app.state.session_factory() as db:
            assert db.get(GrammarRelease,ident).live_snapshot['card']['source']['learning_modes']==['cards','meaning','title_audio','example_audio']
            assert list(db.scalars(select(ConnectionGenerationJob.id)))==previous_jobs


def test_mode_settings_reject_audio_only_and_wrong_book(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,_=seed(app)
        response=client.put(f'/api/textbooks/workflow-book/cards/{ident}/learning-modes',json={'expected_version':version,'learning_modes':['title_audio']})
        assert response.status_code==409
        response=client.put(f'/api/textbooks/no-book/cards/{ident}/learning-modes',json={'expected_version':version,'learning_modes':['cards']})
        assert response.status_code==404
        with app.state.session_factory() as db:assert db.get(Card,ident).version_number==version
