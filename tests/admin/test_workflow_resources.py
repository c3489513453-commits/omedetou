import copy
from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card,GrammarRelease,ConnectionGenerationJob,AudioJob
from test_card_disposition import seed


def test_regenerate_connection_uses_current_card_and_keeps_live_release(runtime_root,monkeypatch):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,_=seed(app)
        client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':version})
        with app.state.session_factory() as db:
            card=db.get(Card,ident);version=card.version_number
            before=copy.deepcopy(db.get(GrammarRelease,ident).live_snapshot)
        queued=[]
        monkeypatch.setattr(app.state.secret_store,'get_connection_dify_key',lambda:'test-key')
        monkeypatch.setattr(app.state.connection_job_runner,'enqueue',queued.append)
        response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/regenerate',json={'expected_version':version,'parts':['connection']})
        assert response.status_code==202,response.text
        assert response.json()['results'][0]['status']=='queued'
        assert len(queued)==1
        with app.state.session_factory() as db:
            assert db.get(GrammarRelease,ident).live_snapshot==before
            assert db.get(GrammarRelease,ident).auto_release is False
            assert list(db.scalars(select(AudioJob)))==[]
            assert db.get(ConnectionGenerationJob,queued[0]).candidate.card_id==ident


def test_combined_regeneration_reports_each_part_failure(runtime_root,monkeypatch):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,_=seed(app)
        monkeypatch.setattr(app.state.secret_store,'get_connection_dify_key',lambda:None)
        response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/regenerate',json={'expected_version':version,'parts':['connection','audio']})
        assert response.status_code==202,response.text
        assert [row['status'] for row in response.json()['results']]==['failed','failed']
        with app.state.session_factory() as db:assert list(db.scalars(select(AudioJob)))==[]


def test_audio_regeneration_uses_saved_card_and_selected_voice_only(runtime_root,monkeypatch):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,_=seed(app)
        with app.state.session_factory() as db:
            card=db.get(Card,ident)
            before_jobs=list(db.scalars(select(ConnectionGenerationJob.id)))
            payload=copy.deepcopy(card.draft_payload)
            payload['content']['reading']='によって'
            card.draft_payload=payload;db.commit()
        from omedetou_admin.api import audio
        observed=[]
        def regenerate_audio(card_id,payload,request):
            with request.app.state.session_factory() as db:
                observed.append((card_id,payload.style_id,db.get(Card,card_id).published_payload['content']['reading']))
            return {'id':123,'requested_count':1}
        monkeypatch.setattr(audio,'regenerate_card',regenerate_audio)
        response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/regenerate',json={'expected_version':version,'parts':['audio'],'style_id':8})
        assert response.status_code==202,response.text
        assert response.json()['results'][0]['status']=='queued'
        assert observed==[(ident,8,'によって')]
        with app.state.session_factory() as db:assert list(db.scalars(select(ConnectionGenerationJob.id)))==before_jobs
