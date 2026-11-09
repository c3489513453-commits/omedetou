import json
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import (ImportBatch, JobStatus, LearningUser, ProcessingJob,
    SourceFile, Textbook, TextbookMaterial, TextbookUploadAttempt)


def test_unified_records_preserve_failed_unimported_and_json_with_scoped_filters(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with app.state.session_factory.begin() as db:
        db.add_all([LearningUser(id='alice',status='active',email='alice@example.test'),LearningUser(id='bob',status='active',email='bob@example.test')]);db.flush()
        books=[Textbook(id='local',title='公共教材',scope_title='公共教材'),Textbook(id='a',title='同名教材',scope_title='private:a',owner_user_id='alice'),Textbook(id='b',title='同名教材',scope_title='private:b',owner_user_id='bob')]
        db.add_all(books);db.flush()
        source=SourceFile(filename='全局缓存名.pdf',stored_path='shared.pdf',sha256='a'*64,media_type='application/pdf',size_bytes=12);db.add(source);db.flush()
        jobs=[]
        for index,(book,title,status) in enumerate(zip(books,['本地任务','Alice的材料.pdf','Bob的材料.pdf'],[JobStatus.COMPLETED,JobStatus.QUEUED,JobStatus.FAILED])):
            job=ProcessingJob(source_file_id=source.id,textbook_id=book.id,book_title=book.scope_title,document_title=title,document_type='ordinary_pdf',status=status,task_key=str(index))
            db.add(job);db.flush();jobs.append(job.id)
            if index:db.add(TextbookMaterial(id=book.id,textbook_id=book.id,source_file_id=source.id,filename=title,level='N1'))
        batch=ImportBatch(filename='本地批次.pdf',kind='processing',source_file_id=source.id,processing_job_id=jobs[0]);db.add(batch);db.flush();batch_id=batch.id
        db.add(ImportBatch(filename='直接导入.json',kind='json'))
        db.add(TextbookUploadAttempt(id='fail-upload',owner_user_id='alice',textbook_name='失败上传',files=[{'filename':'broken.pdf','size_bytes':10}],status='failed',stage='validation',error_summary='无效PDF'))
    with TestClient(app) as client:
        response=client.get('/api/processing-records')
        assert response.status_code==200,response.text
        data=response.json();assert data['total']==5
        assert len({r['id'] for r in data['items']})==5
        assert next(r for r in data['items'] if r['job_id']==jobs[0])['batches'][0]['id']==batch_id
        assert next(r for r in data['items'] if r['job_id']==jobs[2])['batches']==[]
        assert {r['document_title'] for r in client.get('/api/processing-records?origin=local').json()['items']}=={'本地任务','直接导入.json'}
        alice=client.get('/api/processing-records?origin=user&owner_user_id=alice').json()
        assert alice['total']==2 and {r['owner_email'] for r in alice['items']}=={'alice@example.test'}
        assert client.get('/api/processing-records?book_id=b').json()['items'][0]['document_title']=='Bob的材料.pdf'
        assert client.get('/api/processing-records?status=failed&book_id=b').json()['total']==1
        assert client.get('/api/processing-records?q=Alice的材料').json()['total']==1
        assert client.get('/api/processing-records?q=alice@example.test').json()['total']==2
        assert client.get('/api/processing-records?status=upload_failed').json()['items'][0]['record_type']=='upload'
        first=client.get('/api/processing-records?page_size=2').json();second=client.get('/api/processing-records?page_size=2&page=2').json()
        assert first['pages']==3 and len(second['items'])==2
        assert not({r['id'] for r in first['items']}&{r['id'] for r in second['items']})
        assert client.get('/api/processing-records?origin=unknown').status_code==422
        assert {u['id'] for u in data['options']['users']}=={'alice','bob'}
        assert {b['id'] for b in data['options']['books']}=={'local','a','b'}


def test_admin_material_removal_is_versioned_and_preserves_shared_source_and_learning(runtime_root):
    from learning_auth import authenticate
    from test_textbook_api import pdf_bytes
    from omedetou_admin.models import ComprehensiveRound
    from omedetou_admin.comprehensive import create_round
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        authenticate(client,'record-owner')
        book=client.post('/api/learning/textbooks',data={'name':'用户教材','material_level':'N2'},files={'files':('test.pdf',pdf_bytes(),'application/pdf')}).json()['item']
        material=book['materials'][0];path=f"/api/textbooks/{book['id']}/materials/{material['id']}"
        assert client.request('DELETE',path,json={'expected_version':1}).status_code==409
        with app.state.session_factory.begin() as db:
            for job in db.scalars(select(ProcessingJob)):job.status=JobStatus.FAILED
            owner=db.get(Textbook,book['id']).owner_user_id
            db.add(ComprehensiveRound(user_id=owner,book_title=book['scope_title'],state=create_round(['unrelated::0'],4),version=3))
            job=db.scalar(select(ProcessingJob))
            batch=ImportBatch(filename='private.pdf',kind='processing',source_file_id=job.source_file_id,processing_job_id=job.id)
            db.add(batch);db.flush();batch_id=batch.id
        assert client.delete(f'/api/import-batches/{batch_id}').status_code==409
        result=client.request('DELETE',path,json={'expected_version':1})
        assert result.status_code==200,result.text
        assert Path(result.json()['backup_path']).exists()
        row=next(r for r in client.get('/api/processing-records').json()['items'] if r['book_id']==book['id'])
        assert row['status']=='removed' and not row['can_retry']
        with app.state.session_factory() as db:
            assert db.scalar(select(ComprehensiveRound)).state['number']==4
            assert db.scalar(select(ComprehensiveRound)).version==3
            assert len(list(db.scalars(select(SourceFile))))==1
            assert db.get(TextbookMaterial,material['id']).removed_at is not None


def test_local_batch_delete_handles_generated_dependencies_and_rejects_active_jobs(db_session,tmp_path):
    from test_connection_jobs import published_candidate, FakeDify
    from omedetou_admin.connection_jobs import ConnectionJobService
    from omedetou_admin.audio_assets import sync_published_audio_assets, DEFAULT_AUDIO_PRESET
    from omedetou_admin.deletion_service import DeletionService
    from omedetou_admin.models import Card, ConnectionCandidate, AudioAsset
    import pytest
    candidate=published_candidate(db_session);card=db_session.get(Card,candidate.card_id)
    batch=ImportBatch(filename='local.json',kind='json');db_session.add(batch);db_session.flush()
    card.import_batch_id=batch.id;candidate.import_batch_id=batch.id
    service=ConnectionJobService(db_session,FakeDify());service.enqueue([candidate.id]);db_session.commit()
    with pytest.raises(ValueError,match='处理'):
        DeletionService(db_session,tmp_path).delete_batch(batch.id)
    db_session.rollback()
    assert db_session.get(Card,card.id) is not None and db_session.get(ImportBatch,batch.id).deleted_at is None
    service.run_next();sync_published_audio_assets(db_session,card,DEFAULT_AUDIO_PRESET);db_session.commit()
    card_id=card.id;batch_id=batch.id
    deleted=DeletionService(db_session,tmp_path).delete_batch(batch_id)
    assert deleted['deleted_cards']==1 and Path(deleted['backup_path']).exists()
    assert db_session.get(Card,card_id) is None
    assert list(db_session.scalars(select(ConnectionCandidate)))==[]
    assert list(db_session.scalars(select(AudioAsset)))==[]


def test_legacy_display_only_private_scope_cannot_be_hard_deleted(db_session,tmp_path):
    import pytest
    from test_connection_jobs import published_candidate
    from omedetou_admin.models import Card
    from omedetou_admin.deletion_service import DeletionService
    db_session.add(LearningUser(id='legacy-owner',status='active'));db_session.flush()
    db_session.add(Textbook(id='legacy-private',title='旧私有教材',scope_title='private:legacy',owner_user_id='legacy-owner'))
    candidate=published_candidate(db_session);card=db_session.get(Card,candidate.card_id)
    batch=ImportBatch(filename='legacy.json',kind='historical');db_session.add(batch);db_session.flush();card.import_batch_id=batch.id
    for attr in ('published_payload','draft_payload','original_payload'):
        payload=json.loads(json.dumps(getattr(card,attr)));payload['source']['book_title']=None;payload['source']['display']='private:legacy';setattr(card,attr,payload)
    db_session.commit()
    with pytest.raises(ValueError,match='移除材料'):
        DeletionService(db_session,tmp_path).delete_batch(batch.id)
    db_session.rollback()
    assert db_session.get(Card,card.id) is not None
