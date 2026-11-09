from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from omedetou_admin.models import AudioAsset,AudioAssetStatus,Card,ImportBatch,JobStatus,ProcessingJob,SourceFile,Textbook,ConnectionCandidate
from omedetou_admin.processing_service import ProcessingService
from omedetou_admin.schemas import ProcessingJobCreate
from omedetou_admin.private_audio import enqueue_private_audio
from omedetou_admin.textbooks import enqueue_private_connections
from omedetou_admin.audio_assets import sync_published_audio_assets
from omedetou_admin.connection_repository import ConnectionCandidateRepository
from tests.admin.test_audio_assets import add_published_card
from tests.admin.test_audio_jobs import FakeEngine,copy_transcoder
from omedetou_admin.audio_storage import AudioStorage
import pytest


def test_auto_complete_has_distinct_task_identity_and_default_is_manual(db_session):
    source=SourceFile(filename='book.pdf',stored_path='book.pdf',sha256='c'*64,media_type='application/pdf',size_bytes=1)
    db_session.add(source);db_session.commit()
    service=ProcessingService(db_session)
    manual,_=service.create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_title='教材',document_type='ordinary_pdf'))
    automatic,_=service.create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_title='另一本教材',document_type='ordinary_pdf',auto_complete=True))
    assert manual.auto_complete is False and automatic.auto_complete is True
    assert manual.task_key!=automatic.task_key
    from omedetou_admin.automatic_content import processing_workflow
    waiting=processing_workflow(db_session,automatic,configured=False)
    assert waiting['status']=='waiting_configuration' and 'Dify' in waiting['message']


@pytest.mark.parametrize('initial',[False,True])
def test_same_material_cannot_switch_processing_mode_and_duplicate_cards(db_session,initial):
    db=db_session
    source=SourceFile(filename='book.pdf',stored_path='book.pdf',sha256='f'*64,media_type='application/pdf',size_bytes=1)
    other=SourceFile(filename='other.pdf',stored_path='other.pdf',sha256='a'*64,media_type='application/pdf',size_bytes=2)
    db.add_all([source,other]);db.commit()
    service=ProcessingService(db)
    def request(source_id,auto,start=1,end=2):return ProcessingJobCreate(source_file_id=source_id,document_title='教材',document_type='ordinary_pdf',pdf_start=start,pdf_end=end,auto_complete=auto)
    first,_=service.create_job(source.id,request(source.id,initial))
    first.status=JobStatus.COMPLETED;db.commit()
    reused,was_reused=service.create_job(source.id,request(source.id,initial))
    assert was_reused and reused.id==first.id
    with pytest.raises(ValueError,match=f'任务 {first.id}'):
        service.create_job(source.id,request(source.id,not initial))
    different_pages,_=service.create_job(source.id,request(source.id,not initial,3,4))
    different_source,_=service.create_job(other.id,request(other.id,not initial))
    assert different_pages.id!=first.id and different_source.id!=first.id


def test_mode_change_api_returns_explicit_conflict(runtime_root):
    from fastapi.testclient import TestClient
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    from test_textbook_api import pdf_bytes
    app=create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        source=client.post('/api/sources',data={'document_type':'ordinary_pdf'},files={'file':('book.pdf',pdf_bytes(),'application/pdf')}).json()
        payload={'source_file_id':source['id'],'document_title':'教材','document_type':'ordinary_pdf'}
        first=client.post('/api/processing-jobs',json=payload).json()['job']
        second=client.post('/api/processing-jobs',json={**payload,'auto_complete':True})
        assert second.status_code==409
        assert str(first['id']) in second.json()['detail']


def test_mixed_public_book_schedules_only_opted_in_batch(db_session,tmp_path):
    import copy
    db=db_session
    source=SourceFile(filename='book.pdf',stored_path='book.pdf',sha256='d'*64,media_type='application/pdf',size_bytes=1)
    db.add(source);db.commit()
    job,_=ProcessingService(db).create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_title='混合教材',document_type='ordinary_pdf',auto_complete=True))
    batch=ImportBatch(filename='book.pdf',kind='processing',processing_job_id=job.id);db.add(batch);db.flush()
    auto=add_published_card(db)
    import json
    from tests.admin.test_connection_jobs import FIXTURE
    payload=json.loads(FIXTURE.read_text(encoding='utf-8'))['cards'][0];payload['source']['book_title']='混合教材'
    payload['content']['usages']=payload['content']['usages'][:1]
    auto.published_payload=payload;auto.draft_payload=copy.deepcopy(payload);auto.import_batch_id=batch.id
    manual=Card(id='card_manual_test',workflow_status=auto.workflow_status,original_payload=payload,draft_payload=payload,published_payload=payload)
    db.add(manual);db.flush()
    from omedetou_admin.models import CardVersion
    for card in (auto,manual):
        card.versions.append(CardVersion(version_number=card.version_number,payload=payload,action='publish'))
        db.flush()
        sync_published_audio_assets(db,card)
        ConnectionCandidateRepository(db).add_usage(card,0)
    db.commit()
    audio=[];connection=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db.get_bind()),tts_engine=FakeEngine(),audio_storage=AudioStorage(tmp_path/'audio',copy_transcoder),
        audio_job_runner=SimpleNamespace(enqueue=audio.append),connection_job_runner=SimpleNamespace(enqueue=connection.append),connection_dify_client=None,
        secret_store=SimpleNamespace(get_connection_dify_key=lambda:'test')))
    enqueue_private_audio(app,job.textbook_id)
    enqueue_private_connections(app,job.textbook_id)
    db.expire_all()
    assert audio and connection
    assert all(asset.status==AudioAssetStatus.PENDING for asset in db.scalars(select(AudioAsset).where(AudioAsset.card_id==manual.id)))
    assert db.scalar(select(ConnectionCandidate).where(ConnectionCandidate.card_id==manual.id)).status=='eligible'
    assert db.scalar(select(ConnectionCandidate).where(ConnectionCandidate.card_id==auto.id)).status=='queued'
    from omedetou_admin.automatic_content import processing_workflow
    job.status=JobStatus.COMPLETED;db.commit()
    waiting=processing_workflow(db,job,connection_configured=False)
    assert waiting['status']=='waiting_configuration' and '接续' in waiting['message']


@pytest.mark.parametrize('change,expected',[('approved','waiting_review'),('needs_review','waiting_review'),('no_audio','failed'),('pending_audio','failed')])
def test_full_workflow_does_not_claim_processing_without_active_tasks(db_session,change,expected):
    from test_connection_jobs import published_candidate,FakeDify
    from omedetou_admin.connection_jobs import ConnectionJobService
    from omedetou_admin.automatic_content import processing_workflow
    import copy
    db=db_session
    source=SourceFile(filename='b.pdf',stored_path='b.pdf',sha256='e'*64,media_type='application/pdf',size_bytes=1)
    db.add(source);db.commit()
    job,_=ProcessingService(db).create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_title='状态教材',document_type='ordinary_pdf',auto_complete=True))
    batch=ImportBatch(filename='b.pdf',kind='processing',processing_job_id=job.id);db.add(batch);db.flush()
    candidate=published_candidate(db);card=db.get(Card,candidate.card_id)
    payload=copy.deepcopy(card.published_payload);payload['source']['book_title']='状态教材';payload['content']['usages']=payload['content']['usages'][:1]
    card.published_payload=payload;card.import_batch_id=batch.id
    card.versions[-1].payload=payload
    assets=sync_published_audio_assets(db,card)
    for asset in assets:
        asset.status=AudioAssetStatus.PUBLISHED;asset.mp3_relative_path='fixture.mp3'
    job.status=JobStatus.COMPLETED;db.commit()
    service=ConnectionJobService(db,FakeDify());service.enqueue([candidate.id]);service.run_next()
    if change in ('approved','needs_review'):
        candidate.exercise.status=change
    else:
        for asset in assets:asset.status=AudioAssetStatus.STALE if change=='no_audio' else AudioAssetStatus.PENDING
    db.commit()
    result=processing_workflow(db,job)
    assert result['status']==expected and result['message']
