import json
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from omedetou_admin.dify_client import DifyClient
from omedetou_admin.input_checks import POLICY_VERSION,InputCheckError
from omedetou_admin.models import Card,ImportBatch,ProcessingJob,JobStatus,SourceFile
from omedetou_admin.processing_pipeline import ProcessingPipeline
from omedetou_admin.processing_service import ProcessingService,prepare_processing_retry
from omedetou_admin.schemas import ProcessingJobCreate

@pytest.mark.parametrize('decision,code',[('reject','unrelated'),('reject','unsafe'),('review','uncertain')])
def test_blocked_dify_input_never_returns_candidate(tmp_path,decision,code):
    path=tmp_path/'input.json';path.write_text(json.dumps({'blocks':[{'text':'原始文字'}]}),encoding='utf-8')
    def handler(request):
        if request.url.path.endswith('/files/upload'):return httpx.Response(200,json={'id':'file'})
        return httpx.Response(200,json={'data':{'outputs':{'input_check':json.dumps({'decision':decision,'reason_code':code,'policy_version':POLICY_VERSION}), 'candidate_json':'{\"cards\":[]}'}}})
    client=DifyClient('http://test/v1',lambda:'app-secret',client=httpx.Client(transport=httpx.MockTransport(handler),base_url='http://test/v1'))
    with pytest.raises(InputCheckError):client.run(path,'test')


def test_no_text_stops_before_any_model_call(tmp_path):
    path=tmp_path/'empty.json';path.write_text(json.dumps({'blocks':[]}),encoding='utf-8')
    def never(_):raise AssertionError('Empty materials must not invoke Dify')
    client=DifyClient('http://test/v1',lambda:'app-secret',client=httpx.Client(transport=httpx.MockTransport(never),base_url='http://test/v1'))
    with pytest.raises(InputCheckError,match='文字'):client.run(path,'test')


def test_review_stops_pipeline_before_import_and_general_retry_cannot_bypass(db_session,runtime_root):
    source=SourceFile(filename='input.pdf',stored_path='input.pdf',sha256='e'*64,media_type='application/pdf',size_bytes=3);db_session.add(source);db_session.commit()
    job,_=ProcessingService(db_session).create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_type='ordinary_pdf',document_title='输入检查'))
    ident=job.id;factory=sessionmaker(bind=db_session.get_bind())
    class Adapter:
        def prepare(self,job,source,root):
            path=root/'intermediate.json';path.write_text(json.dumps({'blocks':[{'text':'需核对的内容'}]}),encoding='utf-8');return path
    class Checker:
        def run_checked(self,*args,**kwargs):raise InputCheckError('review','uncertain')
        def run(self,*args):raise AssertionError('Must use checked entry')
    ProcessingPipeline(factory,runtime_root,Checker(),{'ordinary_pdf':Adapter()}).run(ident)
    with factory() as db:
        saved=db.get(ProcessingJob,ident)
        assert saved.status==JobStatus.WAITING_REVIEW
        assert saved.result_summary['input_check']['source_sha256']==source.sha256
        assert not list(db.scalars(select(Card))) and not list(db.scalars(select(ImportBatch)))
        assert saved.artifact_paths.get('intermediate') and not saved.artifact_paths.get('candidate')
        with pytest.raises(ValueError,match='核对'):prepare_processing_retry(saved)


def test_admin_input_review_is_source_bound_and_enqueues_only_after_review(runtime_root):
    from fastapi.testclient import TestClient
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    from unittest.mock import patch
    app=create_app(Settings.from_env(runtime_root))
    with app.state.session_factory.begin() as db:
        source=SourceFile(filename='review.pdf',stored_path='review.pdf',sha256='f'*64,media_type='application/pdf',size_bytes=3);db.add(source);db.flush()
        job,_=ProcessingService(db).create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_type='ordinary_pdf',document_title='等待核对'),commit=False)
        job.source_sha256=source.sha256;job.status=JobStatus.WAITING_REVIEW
        job.result_summary={'input_check':InputCheckError('review','uncertain').result(source.sha256)};ident=job.id
    with TestClient(app) as client,patch.object(app.state.secret_store,'get_dify_key',return_value='configured'),patch.object(app.state.job_runner,'enqueue') as enqueue:
        bad=client.post(f'/api/processing-jobs/{ident}/input-review',json={'decision':'allow','source_sha256':'0'*64})
        assert bad.status_code==409 and not enqueue.called
        result=client.post(f'/api/processing-jobs/{ident}/input-review',json={'decision':'allow','source_sha256':'f'*64})
        assert result.status_code==200,result.text
        enqueue.assert_called_once_with(ident)
        assert result.json()['status']=='queued' and result.json()['result_summary']['input_check_override']['reviewer']=='local_admin'
        again=client.post(f'/api/processing-jobs/{ident}/input-review',json={'decision':'reject','source_sha256':'f'*64})
        assert again.status_code==409


@pytest.mark.parametrize('filename,kind',[('bad.pdf','ordinary_pdf'),('bad.docx','ordinary_pdf'),('bad.xmind','xmind'),('bad.exe','ordinary_pdf')])
def test_admin_rejects_wrong_or_corrupt_files_before_queue(runtime_root,filename,kind):
    from fastapi.testclient import TestClient
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        result=client.post('/api/sources',data={'document_type':kind},files={'file':(filename,b'not a valid file','application/octet-stream')})
        assert result.status_code==422,result.text
        with app.state.session_factory() as db:
            assert not list(db.scalars(select(SourceFile))) and not list(db.scalars(select(ProcessingJob)))


def test_rejected_input_cannot_be_retried_or_approved(runtime_root):
    from fastapi.testclient import TestClient
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    app=create_app(Settings.from_env(runtime_root))
    with app.state.session_factory.begin() as db:
        source=SourceFile(filename='rejected.pdf',stored_path='rejected.pdf',sha256='a'*64,media_type='application/pdf',size_bytes=3);db.add(source);db.flush()
        job,_=ProcessingService(db).create_job(source.id,ProcessingJobCreate(source_file_id=source.id,document_type='ordinary_pdf',document_title='无关材料'),commit=False)
        job.status=JobStatus.FAILED;job.result_summary={'input_check':InputCheckError('reject','unrelated').result(source.sha256)};ident=job.id
    with TestClient(app) as client:
        assert client.post(f'/api/processing-jobs/{ident}/retry').status_code==409
        assert client.post(f'/api/processing-jobs/{ident}/input-review',json={'decision':'allow','source_sha256':'a'*64}).status_code==409
        row=next(r for r in client.get('/api/processing-records').json()['items'] if r['job_id']==ident)
        assert row['status']=='input_rejected' and not row['can_retry'] and not row['can_resume'] and not row['can_review_input']
