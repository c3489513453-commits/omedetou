import copy
from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card,GrammarRelease,AudioAsset,AudioAssetStatus,AudioJob,AudioJobItem,ConnectionGenerationJob
from test_card_disposition import seed
from test_audio_jobs import FakeEngine


def test_card_publication_cannot_bypass_audio_with_learning_modes(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        with app.state.session_factory() as db:
            before=copy.deepcopy(db.get(GrammarRelease,ident).live_snapshot)
            for asset in db.scalars(select(AudioAsset)):
                asset.status=AudioAssetStatus.PENDING;asset.mp3_relative_path=None
            db.commit()
        response=client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':version,'learning_modes':['cards','meaning']})
        assert response.status_code==409,response.text
        assert '音频' in response.json()['detail']
        with app.state.session_factory() as db:
            assert db.get(Card,ident).version_number==version
            assert db.get(Card,ident).draft_payload==draft
            assert db.get(GrammarRelease,ident).live_snapshot==before


def test_batch_audio_action_prepares_saved_card_without_publishing_or_generating_connection(runtime_root,monkeypatch):
    app=create_app(Settings.from_env(runtime_root));app.state.tts_engine=FakeEngine()
    queued=[];monkeypatch.setattr(app.state.audio_job_runner,'enqueue',queued.append)
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        assert client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':version}).status_code==200
        with app.state.session_factory() as db:
            version=db.get(Card,ident).version_number
            before=copy.deepcopy(db.get(GrammarRelease,ident).live_snapshot)
            previous_connections=list(db.scalars(select(ConnectionGenerationJob.id)))
        draft['source']['learning_modes']=['cards','meaning']
        draft['content']['reading']='として'
        draft['content']['usages'][0]['connection']=None
        draft['content']['usages'][0]['example']={'ja':None,'zh':None,'reading':None,'highlights':[]}
        saved=client.put(f'/api/cards/{ident}/draft',json={'payload':draft,'expected_version':version}).json()
        response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/workflow-action',json={'action':'retry_audio','expected_version':saved['version_number']})
        assert response.status_code==200,response.text
        item=response.json()['item'];assert len(queued)==1
        assert 'title_audio' in item['learning_modes']
        with app.state.session_factory() as db:
            assert db.get(GrammarRelease,ident).live_snapshot==before
            assert db.get(GrammarRelease,ident).auto_release is False
            assert list(db.scalars(select(ConnectionGenerationJob.id)))==previous_connections
            job=db.get(AudioJob,queued[0]);assert job.requested_count==1
            asset=db.get(AudioAsset,db.scalar(select(AudioJobItem.asset_id).where(AudioJobItem.job_id==job.id)))
            assert asset.kind=='title' and asset.source_text=='として'
        again=client.post(f'/api/textbooks/workflow-book/cards/{ident}/workflow-action',json={'action':'retry_audio','expected_version':item['version_number']})
        assert again.status_code==200,again.text
        assert len(queued)==1



def test_multiple_pending_cards_can_generate_audio_then_publish_without_connection(runtime_root,monkeypatch):
    from omedetou_admin.models import WorkflowStatus
    from omedetou_admin.audio_storage import AudioStorage
    from omedetou_admin.audio_jobs import AudioJobService
    from test_audio_jobs import copy_transcoder
    app=create_app(Settings.from_env(runtime_root));engine=FakeEngine();app.state.tts_engine=engine
    app.state.audio_storage=AudioStorage(runtime_root/'test-speech',copy_transcoder)
    queued=[];monkeypatch.setattr(app.state.audio_job_runner,'enqueue',queued.append)
    with TestClient(app) as client:
        _,_,draft=seed(app)
        ids=['card_bbbbbbbbbbbb','card_cccccccccccc']
        with app.state.session_factory() as db:
            for index,ident in enumerate(ids):
                payload=copy.deepcopy(draft);payload['id']=ident
                payload['source']['learning_modes']=['cards','meaning']
                payload['content']['grammar']=['～として','～という'][index]
                payload['content']['reading']=['として','という'][index]
                payload['content']['usages'][0]['connection']=None
                payload['content']['usages'][0]['example']={'ja':None,'zh':None,'reading':None,'highlights':[]}
                db.add(Card(id=ident,original_payload=payload,draft_payload=payload,workflow_status=WorkflowStatus.PENDING_REVIEW,version_number=1))
            db.commit()
        versions={}
        for ident in ids:
            response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/workflow-action',json={'action':'retry_audio','expected_version':1})
            assert response.status_code==200,response.text
            versions[ident]=response.json()['item']['version_number']
        assert len(queued)==2
        for job_id in queued:
            with app.state.session_factory() as db:AudioJobService(db,engine,app.state.audio_storage).run(job_id)
        assert engine.calls==2
        for ident in ids:
            response=client.post(f'/api/cards/{ident}/disposition',json={'action':'publish','expected_version':versions[ident],'learning_modes':['cards','meaning']})
            assert response.status_code==200,response.text
            with app.state.session_factory() as db:
                release=db.get(GrammarRelease,ident)
                assert release.live_snapshot['audio']['title']
                assert release.live_snapshot['connections']==[]


def test_startup_does_not_backfill_audio_for_historically_published_cards(runtime_root):
    from sqlalchemy import delete
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app):
        ident,_,_=seed(app)
        with app.state.session_factory() as db:
            card=db.get(Card,ident)
            for field in ['draft_payload','published_payload']:
                payload=copy.deepcopy(getattr(card,field));payload['source']['learning_modes']=['cards'];setattr(card,field,payload)
            db.execute(delete(AudioAsset));db.commit()
    restarted=create_app(Settings.from_env(runtime_root))
    with TestClient(restarted):
        with restarted.state.session_factory() as db:
            assert list(db.scalars(select(AudioAsset)))==[]
            assert list(db.scalars(select(AudioJob)))==[]
            assert db.get(Card,ident).published_payload['source']['learning_modes']==['cards']



def test_batch_fill_keeps_existing_custom_voice_audio(runtime_root,monkeypatch):
    from sqlalchemy import delete
    from omedetou_admin.audio_assets import sync_published_audio_assets,AudioPreset
    app=create_app(Settings.from_env(runtime_root));queued=[]
    monkeypatch.setattr(app.state.audio_job_runner,'enqueue',queued.append)
    with TestClient(app) as client:
        ident,version,_=seed(app)
        with app.state.session_factory() as db:
            db.execute(delete(AudioAsset))
            assets=sync_published_audio_assets(db,db.get(Card,ident),AudioPreset(style_id=8,voice_name='custom',model_uuid='custom',preset_version='custom-1'))
            ids={asset.id for asset in assets}
            for asset in assets:asset.status=AudioAssetStatus.PUBLISHED;asset.mp3_relative_path=f'custom/{asset.id}.mp3'
            db.commit()
        response=client.post(f'/api/textbooks/workflow-book/cards/{ident}/workflow-action',json={'action':'retry_audio','expected_version':version})
        assert response.status_code==200,response.text
        assert queued==[]
        with app.state.session_factory() as db:
            assert {asset.id for asset in db.scalars(select(AudioAsset))}==ids
            assert all(asset.style_id==8 for asset in db.scalars(select(AudioAsset)))
