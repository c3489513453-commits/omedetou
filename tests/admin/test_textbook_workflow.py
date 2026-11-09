from types import SimpleNamespace
from unittest.mock import patch
from omedetou_admin.models import JobStatus, ProcessingJob, SourceFile, Textbook
from omedetou_admin.textbook_workflow import retry_textbook


def test_retry_resumes_failed_tasks_but_leaves_imported_content_for_manual_review(db_session):
    db = db_session
    book = Textbook(id='book', title='书', scope_title='书')
    source = SourceFile(filename='book.pdf', stored_path='book.pdf', sha256='a'*64, media_type='application/pdf', size_bytes=3)
    db.add_all([book, source]); db.flush()
    jobs = [ProcessingJob(source_file_id=source.id, textbook_id='book', auto_complete=True, document_type='ordinary_pdf', document_title='book.pdf', task_key=str(i), status=JobStatus.FAILED, last_safe_stage=stage) for i, stage in enumerate(['parsed','imported'])]
    db.add_all(jobs); db.commit()
    queued=[]
    class Context:
        def __enter__(self): return db
        def __exit__(self,*args): pass
    app=SimpleNamespace(state=SimpleNamespace(session_factory=Context, secret_store=SimpleNamespace(get_dify_key=lambda:'configured',get_connection_dify_key=lambda:None),job_runner=SimpleNamespace(enqueue=queued.append)))
    with patch('omedetou_admin.private_audio.enqueue_private_audio', return_value={}), patch('omedetou_admin.textbooks.enqueue_private_connections'):
        result=retry_textbook(app,'book')
    assert queued==[jobs[0].id]
    assert result['resumed']['manual_review']==1
    assert jobs[1].status==JobStatus.FAILED


def test_retry_invalid_generated_json_discards_checkpoint_and_keeps_error_artifact(db_session, tmp_path):
    from omedetou_admin.processing_service import ProcessingService
    db = db_session
    source=SourceFile(filename='a.pdf',stored_path='a.pdf',sha256='b'*64,media_type='application/pdf',size_bytes=1)
    db.add(source);db.flush()
    path=tmp_path/'candidate.json';path.write_text('bad response',encoding='utf-8')
    job=ProcessingJob(source_file_id=source.id,document_type='ordinary_pdf',document_title='a',task_key='retry-json',status=JobStatus.FAILED,last_safe_stage='generated',artifact_paths={'candidate':str(path),'intermediate':'preserve.json'})
    db.add(job);db.commit()
    ProcessingService(db).retry(job.id)
    assert job.status==JobStatus.QUEUED
    assert job.last_safe_stage=='parsed'
    assert 'candidate' not in job.artifact_paths
    assert job.artifact_paths['intermediate']=='preserve.json'
    from pathlib import Path
    assert Path(job.artifact_paths['failed_candidate']).read_text(encoding='utf-8')=='bad response'
