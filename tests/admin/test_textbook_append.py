import copy
import json
from fastapi.testclient import TestClient
from sqlalchemy import select
from learning_auth import authenticate
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Textbook, ProcessingJob, UserTextbookPlan, UserTextbookSelection, ComprehensiveRound
from omedetou_admin.comprehensive import create_round
from test_textbook_api import pdf_bytes


def test_append_preserves_book_plan_round_and_deduplicates_pending_material(runtime_root, monkeypatch):
    app = create_app(Settings.from_env(runtime_root))
    with TestClient(app) as owner, TestClient(app) as other:
        authenticate(owner, 'append-owner'); authenticate(other, 'append-other')
        book = owner.post('/api/learning/textbooks', data={'name':'持续学习','color':'#89977e'}, files={'files':('first.pdf',pdf_bytes(),'application/pdf')}).json()['item']
        with app.state.session_factory.begin() as db:
            target = db.get(Textbook, book['id'])
            db.add(UserTextbookSelection(user_id=target.owner_user_id, textbook_id=target.id))
            db.add(UserTextbookPlan(user_id=target.owner_user_id,textbook_id=target.id,daily_goal=50))
            state = create_round(['old::0'], 3)
            db.add(ComprehensiveRound(user_id=target.owner_user_id,book_title=target.scope_title,state=state,version=7))
        url=f"/api/learning/textbooks/{book['id']}/materials"
        assert other.post(url,files={'files':('new.pdf',pdf_bytes(200),'application/pdf')}).status_code==404
        files=[('files',('new.pdf',pdf_bytes(200),'application/pdf')),('files',('again.pdf',pdf_bytes(200),'application/pdf'))]
        response=owner.post(url,files=files,headers={'Idempotency-Key':'append-1'})
        assert response.status_code==200,response.text
        assert response.json()['added_files']==1 and response.json()['duplicate_files']==1
        assert response.json()['selected_id']==book['id']
        assert owner.post(url,files=files,headers={'Idempotency-Key':'append-1'}).status_code==200
        assert owner.post(url,files=files,headers={'Idempotency-Key':'append-2'}).json()['added_files']==0
        with app.state.session_factory() as db:
            assert len(list(db.scalars(select(Textbook))))==1
            assert len(list(db.scalars(select(ProcessingJob))))==2
            target=db.get(Textbook,book['id'])
            assert target.title=='持续学习' and target.color=='#89977e'
            assert db.get(UserTextbookPlan,(target.owner_user_id,target.id)).daily_goal==50
            saved=db.scalar(select(ComprehensiveRound))
            assert saved.state==state and saved.version==7
        assert len(response.json()['item']['materials'])==2
        bad=owner.post(url,files={'files':('bad.pdf',b'invalid','application/pdf')})
        assert bad.status_code==422
        audit=owner.get('/api/textbook-uploads?status=failed').json()['items'][0]
        assert audit['textbook_id']==book['id']
        from omedetou_admin.source_store import SourceStore
        original=SourceStore.save
        writes=[]
        def fail_second(self,*args,**kwargs):
            writes.append(True)
            if len(writes)==2:raise OSError('disk failure')
            return original(self,*args,**kwargs)
        monkeypatch.setattr(SourceStore,'save',fail_second)
        failure=owner.post(url,files=[('files',('a.pdf',pdf_bytes(300),'application/pdf')),('files',('b.pdf',pdf_bytes(400),'application/pdf'))])
        assert failure.status_code==422
        with app.state.session_factory() as db:
            assert len(list(db.scalars(select(ProcessingJob))))==2


def test_appended_book_keeps_ready_material_available(db_session,tmp_path):
    from types import SimpleNamespace
    from sqlalchemy.orm import sessionmaker
    from omedetou_admin.audio_jobs import AudioJobService
    from omedetou_admin.audio_storage import AudioStorage
    from test_audio_jobs import FakeEngine, copy_transcoder
    from omedetou_admin.private_audio import enqueue_private_audio
    from omedetou_admin.connection_jobs import ConnectionJobService
    from omedetou_admin.connection_repository import ConnectionCandidateRepository
    from test_connection_jobs import FakeDify, published_candidate
    from omedetou_admin.models import Card, TextbookUploadAttempt, WorkflowStatus, LearningUser
    from omedetou_admin.textbooks import textbook_item, learning_card_available
    from omedetou_admin.models import SourceFile, TextbookMaterial, JobStatus
    db_session.add(LearningUser(id='owner',status='active'));db_session.flush()
    book=Textbook(id='private-book',title='教材',scope_title='private:book',owner_user_id='owner')
    db_session.add(book);db_session.flush()
    initial=published_candidate(db_session);card=db_session.get(Card,initial.card_id)
    for attr in ('original_payload','draft_payload','published_payload'):
        value=copy.deepcopy(getattr(card,attr));value['source']['book_title']=book.scope_title;value['content']['usages']=value['content']['usages'][:1];setattr(card,attr,value)
    card.versions[-1].payload=copy.deepcopy(card.published_payload)
    source=SourceFile(filename='ready.pdf',stored_path='ready.pdf',sha256='c'*64,media_type='application/pdf',size_bytes=3)
    db_session.add(source);db_session.flush();card.source_file_id=source.id
    db_session.add(TextbookMaterial(id='ready-material',textbook_id=book.id,source_file_id=source.id,filename='ready.pdf',level=None))
    db_session.add(ProcessingJob(source_file_id=source.id,textbook_id=book.id,book_title=book.scope_title,document_title='ready.pdf',document_type='ordinary_pdf',status=JobStatus.COMPLETED,task_key='ready'))
    from omedetou_admin.audio_assets import sync_published_audio_assets, DEFAULT_AUDIO_PRESET
    sync_published_audio_assets(db_session,card,DEFAULT_AUDIO_PRESET);db_session.commit()
    queued=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),tts_engine=FakeEngine(),audio_storage=AudioStorage(tmp_path/'audio',copy_transcoder),audio_job_runner=SimpleNamespace(enqueue=queued.append)))
    candidate=ConnectionCandidateRepository(db_session).add_usage(card,0)
    jobs=ConnectionJobService(db_session,FakeDify());ids=jobs.enqueue([candidate.id]).job_ids;run=jobs.run_next();assert run.status=='persisted',jobs.get(ids[0]).error_summary
    enqueue_private_audio(app,book.id)
    processing=textbook_item(db_session,book,'owner',configured=True,connection_configured=True)
    assert processing['materials'][0]['status']=='processing'
    AudioJobService(db_session,app.state.tts_engine,app.state.audio_storage).run(queued[0])
    db_session.expire_all()
    state=textbook_item(db_session,book,'owner',configured=True,connection_configured=True)
    assert state['status']=='ready',json.dumps(state)
    assert state['materials'][0]['status']=='ready' and not state['materials'][0]['busy']
    problem=SourceFile(filename='failed.pdf',stored_path='failed.pdf',sha256='d'*64,media_type='application/pdf',size_bytes=3)
    db_session.add(problem);db_session.flush()
    db_session.add(TextbookMaterial(id='bad-material',textbook_id=book.id,source_file_id=problem.id,filename='failed.pdf',level=None))
    bad=ProcessingJob(source_file_id=problem.id,textbook_id=book.id,book_title=book.scope_title,document_title='failed.pdf',document_type='ordinary_pdf',status=JobStatus.FAILED,task_key='bad')
    db_session.add(bad);db_session.flush()
    statuses={m['id']:m['status'] for m in textbook_item(db_session,book,'owner')['materials']}
    assert statuses=={'ready-material':'ready','bad-material':'failed'}
    from omedetou_admin.models import JobStatus
    bad.status=JobStatus.QUEUED;db_session.flush()
    statuses={m['id']:m['status'] for m in textbook_item(db_session,book,'owner')['materials']}
    assert statuses=={'ready-material':'ready','bad-material':'processing'}
    bad.status=JobStatus.FAILED;db_session.commit()
    db_session.add(TextbookUploadAttempt(id='append',owner_user_id='owner',textbook_id=book.id,textbook_name=book.title,files=[],status='accepted',stage='append_queued'))
    payload=copy.deepcopy(card.published_payload);payload['id']='card_123456abcdef'
    new=Card(id=payload['id'],original_payload=payload,draft_payload=payload,published_payload=payload,workflow_status=WorkflowStatus.PUBLISHED,version_number=1)
    db_session.add(new);db_session.commit()
    item=textbook_item(db_session,book,'owner',configured=True,connection_configured=True)
    assert item['status']=='ready' and item['total']==1 and item['pending_total']==1
    assert learning_card_available(db_session,card,'owner')
    assert not learning_card_available(db_session,new,'owner')
