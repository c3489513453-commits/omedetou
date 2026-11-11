import copy
from fastapi.testclient import TestClient
from sqlalchemy import select,func
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card,GrammarRelease,AudioJob,ConnectionGenerationJob,AudioAssetStatus
from omedetou_admin.grammar_release import ensure_release
from test_grammar_workflow import scoped_ready


def seed(app):
    with app.state.session_factory() as db:
        book,card,candidate,assets=scoped_ready(db)
        ensure_release(db,card);db.commit()
        for asset in assets:
            path=app.state.settings.audio_root/asset.mp3_relative_path
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'test-audio')
        return card.id,card.version_number,copy.deepcopy(card.draft_payload)


def test_warehouse_and_publish_have_explicit_effect_without_generation(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        stored=client.post('/api/cards/'+ident+'/disposition',json={'action':'warehouse','expected_version':version})
        assert stored.status_code==200,stored.text
        assert stored.json()['card']['workflow_status']=='archived'
        assert stored.json()['card']['release']['status']=='unpublished'
        assert client.post('/api/cards/'+ident+'/disposition',json={'action':'publish','expected_version':999}).status_code==409
        published=client.post('/api/cards/'+ident+'/disposition',json={'action':'publish','expected_version':version})
        assert published.status_code==200,published.text
        assert published.json()['card']['release']['status']=='published'
        with app.state.session_factory() as db:
            assert db.scalar(select(func.count()).select_from(AudioJob))==0
            assert db.scalar(select(func.count()).select_from(ConnectionGenerationJob))==1
            assert not db.get(GrammarRelease,ident).suspended


def test_publish_minor_card_change_reuses_ready_resources(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        draft['content']['usages'][0]['notes']='修正说明'
        saved=client.put('/api/cards/'+ident+'/draft',json={'payload':draft,'expected_version':version}).json()
        result=client.post('/api/cards/'+ident+'/disposition',json={'action':'publish','expected_version':saved['version_number']})
        assert result.status_code==200,result.text
        with app.state.session_factory() as db:
            release=db.get(GrammarRelease,ident)
            assert release.live_snapshot['card']['content']['usages'][0]['notes']=='修正说明'
            assert db.scalar(select(func.count()).select_from(AudioJob))==0
            assert db.scalar(select(func.count()).select_from(ConnectionGenerationJob))==1


def test_failed_publish_keeps_versions_and_live_snapshot(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        ident,version,draft=seed(app)
        draft['content']['usages'][0]['notes']='发布失败仍保留草稿'
        saved=client.put('/api/cards/'+ident+'/draft',json={'payload':draft,'expected_version':version}).json()
        version=saved['version_number']
        with app.state.session_factory() as db:
            card=db.get(Card,ident);release=db.get(GrammarRelease,ident)
            before=copy.deepcopy(release.live_snapshot)
            from omedetou_admin.models import AudioAsset
            for asset in db.scalars(select(AudioAsset).where(AudioAsset.card_id==ident)):asset.status=AudioAssetStatus.PENDING;asset.mp3_relative_path=None
            db.commit()
        result=client.post('/api/cards/'+ident+'/disposition',json={'action':'publish','expected_version':version})
        assert result.status_code==409
        with app.state.session_factory() as db:
            assert db.get(Card,ident).version_number==version
            assert db.get(GrammarRelease,ident).live_snapshot==before
            assert db.scalar(select(func.count()).select_from(AudioJob))==0
