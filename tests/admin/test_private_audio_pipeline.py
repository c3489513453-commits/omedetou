from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from omedetou_admin.models import AudioAsset, AudioAssetStatus, AudioJob, LearningUser, Textbook
from omedetou_admin.audio_assets import sync_published_audio_assets
from omedetou_admin.audio_jobs import AudioJobService
from omedetou_admin.audio_storage import AudioStorage
from tests.admin.test_audio_assets import add_published_card
from tests.admin.test_audio_jobs import FakeEngine, copy_transcoder
import pytest
import copy


def setup_private(db, tmp_path):
    db.add(LearningUser(id='owner', status='active')); db.flush()
    book = Textbook(id='private-book', title='私有书', scope_title='private:book', owner_user_id='owner')
    db.add(book)
    card = add_published_card(db)
    payload = dict(card.published_payload)
    payload['source'] = {**payload['source'], 'book_title': book.scope_title}
    card.published_payload = payload
    card.draft_payload = copy.deepcopy(payload)
    sync_published_audio_assets(db, card); db.commit()
    queued=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db.get_bind()),
        tts_engine=FakeEngine(), audio_storage=AudioStorage(tmp_path/'audio',copy_transcoder),
        audio_job_runner=SimpleNamespace(enqueue=queued.append)))
    return app, book, card, queued


def test_private_default_audio_enqueued_once_and_published(db_session,tmp_path):
    from omedetou_admin.private_audio import enqueue_private_audio, private_audio_state
    app,book,card,queued=setup_private(db_session,tmp_path)
    enqueue_private_audio(app,book.id); enqueue_private_audio(app,book.id)
    assert len(queued)==1
    with app.state.session_factory() as db:
        AudioJobService(db,app.state.tts_engine,app.state.audio_storage).run(queued[0])
        assets=list(db.scalars(select(AudioAsset)))
        assert all(asset.status==AudioAssetStatus.PUBLISHED for asset in assets)
        assert private_audio_state(db,[card])['audio_status']=='ready'
    enqueue_private_audio(app,book.id)
    assert len(queued)==1


def test_auto_audio_preserves_admin_edits_and_exposes_failure(db_session,tmp_path):
    from omedetou_admin.private_audio import enqueue_private_audio, private_audio_state
    app,book,card,queued=setup_private(db_session,tmp_path)
    asset=db_session.scalar(select(AudioAsset)); asset.synthesis_text_override='人工校对';asset.version_number=2
    db_session.commit()
    enqueue_private_audio(app,book.id)
    assert not queued
    assert private_audio_state(db_session,[card])['audio_status']=='waiting_review'
    asset.synthesis_text_override=None;asset.version_number=1;asset.status=AudioAssetStatus.FAILED;asset.error_summary='engine offline'
    db_session.commit()
    assert private_audio_state(db_session,[card])['audio_status']=='failed'
    enqueue_private_audio(app,book.id,retry=True)
    assert len(queued)==1


def test_auto_failure_is_visible_and_explicit_retry_publishes(db_session,tmp_path):
    from omedetou_admin.private_audio import enqueue_private_audio, private_audio_state
    app,book,card,queued=setup_private(db_session,tmp_path)
    enqueue_private_audio(app,book.id)
    with app.state.session_factory() as db:
        AudioJobService(db,FakeEngine(failures=100),app.state.audio_storage).run(queued[0])
        state=private_audio_state(db,[card])
        assert state['audio_status']=='failed'
        assert state['audio_failures'] and state['audio_count']==0
    enqueue_private_audio(app,book.id)
    assert len(queued)==1
    enqueue_private_audio(app,book.id,retry=True)
    with app.state.session_factory() as db:
        AudioJobService(db,FakeEngine(),app.state.audio_storage).run(queued[-1])
        assert private_audio_state(db,[card])['audio_status']=='ready'


def test_admin_change_after_enqueue_is_not_automatically_published(db_session,tmp_path):
    from omedetou_admin.private_audio import enqueue_private_audio
    app,book,card,queued=setup_private(db_session,tmp_path)
    enqueue_private_audio(app,book.id)
    with app.state.session_factory() as db:
        asset=db.scalar(select(AudioAsset))
        asset.synthesis_text_override='人工读法';asset.version_number+=1;db.commit()
        AudioJobService(db,FakeEngine(),app.state.audio_storage).run(queued[0])
        db.refresh(asset)
        assert asset.synthesis_text_override=='人工读法'
        assert asset.status==AudioAssetStatus.GENERATED


def test_corrected_card_replaces_untouched_auto_audio_only(db_session,tmp_path):
    from omedetou_admin.private_audio import enqueue_private_audio
    app,book,card,queued=setup_private(db_session,tmp_path)
    enqueue_private_audio(app,book.id)
    with app.state.session_factory() as db:
        service=AudioJobService(db,FakeEngine(),app.state.audio_storage)
        service.run(queued[0])
        old=db.scalar(select(AudioAsset).where(AudioAsset.slot_key=='title'))
        saved=db.get(type(card),card.id)
        import copy
        payload=copy.deepcopy(saved.published_payload);payload['content']['reading']='しゅうせい'
        saved.published_payload=payload
        saved.draft_payload=copy.deepcopy(payload)
        sync_published_audio_assets(db,saved);db.commit();old_id=old.id
    enqueue_private_audio(app,book.id)
    with app.state.session_factory() as db:
        AudioJobService(db,FakeEngine(),app.state.audio_storage).run(queued[-1])
        assert db.get(AudioAsset,old_id).status==AudioAssetStatus.ARCHIVED
        published=db.scalar(select(AudioAsset).where(AudioAsset.slot_key=='title',AudioAsset.status==AudioAssetStatus.PUBLISHED))
        assert published.source_text=='しゅうせい'


@pytest.mark.parametrize('public',[False,True])
def test_upload_to_private_ready_runs_grammar_connections_and_default_audio(runtime_root,monkeypatch,public):
    import json
    from fastapi.testclient import TestClient
    from learning_auth import authenticate
    from test_textbook_api import pdf_bytes
    from test_processing_pipeline import final_candidate
    from test_connection_jobs import FakeDify
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    from omedetou_admin.processing_pipeline import ProcessingPipeline
    from omedetou_admin.connection_jobs import ConnectionJobService
    from omedetou_admin.textbooks import enqueue_private_connections
    from omedetou_admin.private_audio import enqueue_private_audio
    app=create_app(Settings.from_env(project_root=runtime_root))
    class Adapter:
        def prepare(self,job,source,root):
            root.mkdir(parents=True,exist_ok=True); path=root/'intermediate.json'
            path.write_text(json.dumps({'envelope_version':'1.1','document':{'title':'测试资料','type':'ordinary_pdf'},'extraction_method':'mineru_text','blocks':[],'warnings':[]}),encoding='utf-8')
            return path
    class GrammarDify:
        def run(self,path,user):
            candidate=final_candidate();card=candidate['cards'][0]
            card['content']['grammar']='～甲斐があって'
            card['content']['usages'][0].update(meaning='表示努力得到了回报。',connection='动词た形＋甲斐があって',example={'ja':'努力した甲斐があって、合格できた。','zh':'努力有了回报，成功考上了。','grammar_matches':[{'surfaces':['甲斐があって']}]})
            return json.dumps(candidate,ensure_ascii=False)
    with TestClient(app) as client:
        authenticate(client)
        monkeypatch.setattr(app.state.secret_store,'get_dify_key',lambda:'test')
        monkeypatch.setattr(app.state.secret_store,'get_connection_dify_key',lambda:'test')
        parsing=[];connections=[];audio=[]
        monkeypatch.setattr(app.state.job_runner,'enqueue',parsing.append)
        monkeypatch.setattr(app.state.connection_job_runner,'enqueue',connections.append)
        monkeypatch.setattr(app.state.audio_job_runner,'enqueue',audio.append)
        app.state.connection_dify_client=FakeDify()
        app.state.tts_engine=FakeEngine()
        app.state.audio_storage=AudioStorage(runtime_root/'test-audio',copy_transcoder)
        if public:
            source=client.post('/api/sources',data={'document_type':'ordinary_pdf'},files={'file':('book.pdf',pdf_bytes(),'application/pdf')}).json()
            result=client.post('/api/processing-jobs',json={'source_file_id':source['id'],'document_title':'公共一键教材','document_type':'ordinary_pdf','auto_complete':True})
            assert result.status_code==200,result.text
            job_id=result.json()['job']['id'];book={'id':result.json()['job']['textbook_id']}
            assert result.json()['job']['auto_complete'] is True
        else:
            result=client.post('/api/learning/textbooks',data={'name':'完整私有教材'},files=[('files',('book.pdf',pdf_bytes(),'application/pdf'))])
            assert result.status_code==200,result.text
            book=result.json()['item']
        assert len(parsing)==1
        pipeline=ProcessingPipeline(app.state.session_factory,runtime_root/'test-jobs',GrammarDify(),{'ordinary_pdf':Adapter()},upload_root=app.state.settings.upload_root,
            private_publication_handler=lambda bid:(enqueue_private_connections(app,bid),enqueue_private_audio(app,bid)))
        pipeline.run(parsing[0])
        assert connections and audio
        with app.state.session_factory() as db:
            ConnectionJobService(db,app.state.connection_dify_client).run_next()
        midway=client.get('/api/learning/textbooks').json()['items'][0]
        # Components are production-ready independently, but neither public nor
        # private learners may see an incomplete grammar release.
        assert client.get('/api/learning/cards').json()['cards']==[]
        with app.state.session_factory() as db:
            from omedetou_admin.models import ConnectionCandidate,Card,GrammarRelease
            produced=db.scalar(select(Card))
            candidate=db.scalar(select(ConnectionCandidate).where(ConnectionCandidate.card_id==produced.id))
            assert candidate.exercise.status=='published'
            assert db.get(GrammarRelease,produced.id).live_snapshot is None
        if public:
            assert client.get(f'/api/processing-jobs/{job_id}').json()['full_workflow']['status']!='ready'
        else:
            assert midway['status']!='ready'
        with app.state.session_factory() as db:
            AudioJobService(db,app.state.tts_engine,app.state.audio_storage).run(audio[0])
        if public:
            assert client.get('/api/learning/cards').json()['cards']==[]
            assert client.get(f'/api/processing-jobs/{job_id}').json()['full_workflow']['status']=='waiting_review'
            with app.state.session_factory() as db:
                produced=db.scalar(select(Card));card_id=produced.id;version=produced.version_number
                release=db.get(GrammarRelease,card_id)
                assert release.live_snapshot is None and release.auto_release is False
            released=client.post(f'/api/textbooks/{book["id"]}/cards/{card_id}/workflow-action',json={'action':'publish_grammar','expected_version':version})
            assert released.status_code==200,released.text
        else:
            with app.state.session_factory() as db:
                produced=db.scalar(select(Card));release=db.get(GrammarRelease,produced.id)
                assert release.auto_release is True and release.live_snapshot
        assert len(client.get('/api/learning/cards').json()['cards'])==1
        done=client.get('/api/learning/textbooks').json()['items'][0]
        assert done['status']=='ready' and done['audio_status']=='ready'
        assert done['connection_count']==1 and done['audio_count']==done['audio_total']==2
        if public:
            assert client.get(f'/api/processing-jobs/{job_id}').json()['full_workflow']['status']=='ready'
        assert client.post('/api/learning/textbooks/selection',json={'textbook_id':book['id']}).status_code==200
