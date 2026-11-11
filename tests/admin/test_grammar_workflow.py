import copy
from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from omedetou_admin.models import Card,Textbook,WorkflowStatus,AudioAsset,AudioAssetStatus,AudioJob,AudioJobItem,ReviewIssue
from test_connection_jobs import published_candidate,FakeDify
from omedetou_admin.connection_jobs import ConnectionJobService
from omedetou_admin.connection_service import ConnectionExerciseService
from omedetou_admin.audio_assets import sync_published_audio_assets
from omedetou_admin.grammar_workflow import grammar_issues,run_grammar_action


def scoped_ready(db):
    candidate=published_candidate(db);card=db.get(Card,candidate.card_id)
    payload=copy.deepcopy(card.published_payload);payload['content']['usages']=payload['content']['usages'][:1]
    card.draft_payload=payload;card.published_payload=payload;card.versions[0].payload=payload
    scope=payload['source'].get('book_title') or payload['source']['display']
    book=Textbook(id='workflow-book',title='流程教材',scope_title=scope);db.add(book);db.commit()
    dify=FakeDify();service=ConnectionJobService(db,dify);service.enqueue([candidate.id]);service.run_next()
    exercise=candidate.exercise;ConnectionExerciseService(db).approve_and_publish(exercise.id,exercise.current_version_number)
    assets=sync_published_audio_assets(db,card)
    for asset in assets:asset.status=AudioAssetStatus.PUBLISHED;asset.mp3_relative_path=f'test/{asset.id}.mp3'
    db.commit();return book,card,candidate,assets


def test_grammar_projection_locates_failed_audio_without_marking_successful_stages_failed(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    asset=next(a for a in assets if a.kind=='example');asset.status=AudioAssetStatus.FAILED;asset.error_summary='语音服务连接超时';db_session.commit()
    data=grammar_issues(db_session,book)
    assert data['total']==1
    row=data['items'][0];stages={s['key']:s for s in row['stages']}
    assert row['card_id']==card.id and row['completed_stages']==2
    assert stages['card']['status']=='ready' and stages['connection']['status']=='ready'
    assert stages['audio']['status']=='failed' and '语音服务连接超时' in str(stages['audio']['errors'])
    assert any(a['key']=='retry_audio' for a in stages['audio']['actions'])
    assert not stages['card']['actions']


def test_audio_stage_retry_only_queues_failed_slot_and_keeps_published_title(db_session,tmp_path):
    from omedetou_admin.audio_storage import AudioStorage
    from test_audio_jobs import FakeEngine,copy_transcoder
    book,card,candidate,assets=scoped_ready(db_session)
    title=next(a for a in assets if a.kind=='title');failed=next(a for a in assets if a.kind=='example')
    failed.status=AudioAssetStatus.FAILED;failed.mp3_relative_path=None;db_session.commit()
    queued=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),
        secret_store=SimpleNamespace(get_connection_dify_key=lambda:'key'),connection_dify_client=FakeDify(),
        connection_job_runner=SimpleNamespace(enqueue=lambda i:None),tts_engine=FakeEngine(),
        audio_storage=AudioStorage(tmp_path/'audio',copy_transcoder),audio_job_runner=SimpleNamespace(enqueue=queued.append)))
    version=card.version_number
    result=run_grammar_action(app,book.id,card.id,'retry_audio',version)
    assert queued and result['item']['card_id']==card.id
    db_session.expire_all()
    assert db_session.get(Card,card.id).version_number==version
    assert db_session.get(AudioAsset,title.id).status==AudioAssetStatus.PUBLISHED
    job=db_session.get(AudioJob,queued[0]);assert job.requested_count==1
    assert [item.asset_id for item in db_session.scalars(select(AudioJobItem).where(AudioJobItem.job_id==job.id))]==[failed.id]
    again=run_grammar_action(app,book.id,card.id,'retry_audio',version)
    assert len(queued)==1 and '音频任务 0 项' in again['message']


def test_invalid_card_shows_meaning_error_and_blocks_downstream(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    payload=copy.deepcopy(card.draft_payload);payload['content']['usages'][0]['meaning']='';card.draft_payload=payload
    card.workflow_status=WorkflowStatus.HAS_ISSUES;db_session.add(ReviewIssue(card_id=card.id,issue_type='schema_invalid',message='用法1含义为空'));db_session.commit()
    data=grammar_issues(db_session,book);stages={s['key']:s for s in data['items'][0]['stages']}
    assert stages['card']['status']=='failed' and '含义' in str(stages['card']['errors'])
    assert stages['connection']['status']=='blocked' and stages['audio']['status']=='blocked'
    assert all(a['key'] not in {'retry_audio','retry_connection'} for s in stages.values() for a in s['actions'])


def test_workbench_endpoints_require_correct_book_and_card_version(runtime_root):
    from fastapi.testclient import TestClient
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    app=create_app(Settings.from_env(runtime_root))
    with app.state.session_factory() as db:
        book,card,candidate,assets=scoped_ready(db)
        card_id=card.id;version=card.version_number
        failed=next(asset for asset in assets if asset.kind=='example');failed.status=AudioAssetStatus.FAILED;db.commit()
    with TestClient(app) as client:
        response=client.get(f'/api/textbooks/{book.id}/workflow-issues');assert response.status_code==200,response.text
        assert response.json()['total']==1
        assert client.post(f'/api/textbooks/{book.id}/cards/{card_id}/workflow-action',json={'action':'retry_audio','expected_version':version+1}).status_code==409
        assert client.post(f'/api/textbooks/missing/cards/{card_id}/workflow-action',json={'action':'retry_audio','expected_version':version}).status_code==404
        assert client.get('/api/textbooks/missing/workflow-issues').status_code==404
        assert client.get(f'/api/textbooks/{book.id}/workflow-issues?page_size=0').status_code==422


def test_malformed_card_content_is_reported_instead_of_breaking_diagnostics(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    payload=copy.deepcopy(card.draft_payload);payload['content']['usages']=[None];card.draft_payload=payload;card.workflow_status=WorkflowStatus.HAS_ISSUES;db_session.commit()
    data=grammar_issues(db_session,book)
    stage=data['items'][0]['stages'][0]
    assert stage['status']=='failed' and stage['errors']


def test_deleted_batch_and_removed_material_cannot_be_repaired(db_session,tmp_path):
    import pytest
    from omedetou_admin.models import ImportBatch,utc_now
    book,card,candidate,assets=scoped_ready(db_session)
    batch=ImportBatch(filename='deleted.pdf',kind='processing',deleted_at=utc_now());db_session.add(batch);db_session.flush();card.import_batch_id=batch.id;db_session.commit()
    assert grammar_issues(db_session,book)['total']==0
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind())))
    with pytest.raises(KeyError):run_grammar_action(app,book.id,card.id,'retry_audio',card.version_number)


def test_mixed_failed_and_running_audio_keeps_polling(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    assets[0].status=AudioAssetStatus.FAILED;assets[1].status=AudioAssetStatus.GENERATING;db_session.commit()
    data=grammar_issues(db_session,book)
    assert data['items'][0]['stages'][2]['status']=='failed'
    assert data['has_running']


def test_textbook_problem_count_includes_downstream_failures_once_per_grammar(db_session):
    from omedetou_admin.textbooks import textbook_item
    book,card,candidate,assets=scoped_ready(db_session)
    assert textbook_item(db_session,book,admin=True)['management_summary']['problem_cards']==0
    assets[0].status=AudioAssetStatus.FAILED;candidate.status='generation_failed';db_session.commit()
    assert textbook_item(db_session,book,admin=True)['management_summary']['problem_cards']==1


def test_archived_grammar_is_not_a_repair_candidate(db_session):
    import pytest
    book,card,candidate,assets=scoped_ready(db_session)
    card.workflow_status=WorkflowStatus.ARCHIVED;db_session.commit()
    assert grammar_issues(db_session,book)['total']==0
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind())))
    with pytest.raises(KeyError):run_grammar_action(app,book.id,card.id,'publish_card',card.version_number)


def test_input_failure_in_another_range_of_the_same_file_does_not_block_this_grammar(db_session):
    from omedetou_admin.models import SourceFile,ProcessingJob,ImportBatch,JobStatus
    book,card,candidate,assets=scoped_ready(db_session)
    source=SourceFile(filename='chapters.pdf',stored_path='chapters.pdf',sha256='7'*64,media_type='application/pdf',size_bytes=1);db_session.add(source);db_session.flush()
    good=ProcessingJob(source_file_id=source.id,textbook_id=book.id,status=JobStatus.COMPLETED,document_type='ordinary_pdf',document_title='第一课',task_key='good-range')
    bad=ProcessingJob(source_file_id=source.id,textbook_id=book.id,status=JobStatus.FAILED,document_type='ordinary_pdf',document_title='无关页面',task_key='bad-range',result_summary={'input_check':{'decision':'reject','message':'不是语法'}})
    db_session.add_all([good,bad]);db_session.flush()
    batch=ImportBatch(filename='chapters.pdf',kind='processing',source_file_id=source.id,processing_job_id=good.id);db_session.add(batch);db_session.flush()
    card.source_file_id=source.id;card.import_batch_id=batch.id;db_session.commit()
    data=grammar_issues(db_session,book,card_id=card.id)
    assert data['items'][0]['stages'][0]['status']=='ready'
    assert any(row['job_id']==bad.id for row in data['material_issues'])


def test_admin_startup_preserves_archived_audio_history_and_files(runtime_root):
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    settings=Settings.from_env(runtime_root);app=create_app(settings)
    with app.state.session_factory() as db:
        book,card,candidate,assets=scoped_ready(db)
        archived=AudioAsset(card_id=card.id,slot_key='old-example',kind='example',usage_index=0,source_text='古い例文',adapted_text='古い例文',input_fingerprint='archived-test',engine='test',engine_version='1',model_uuid='test',voice_name='test',style_id=1,preset_version='test',speed=1,pitch=0,status=AudioAssetStatus.ARCHIVED,mp3_relative_path='archived/example.mp3')
        db.add(archived);db.commit();ident=archived.id
    file=settings.audio_root/'archived/example.mp3';file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(b'historical audio')
    restarted=create_app(settings)
    with restarted.state.session_factory() as db:
        assert db.get(AudioAsset,ident).status==AudioAssetStatus.ARCHIVED
    assert file.read_bytes()==b'historical audio'


def test_example_reading_is_optional_but_title_reading_is_required(db_session):
    from omedetou_admin.grammar_workflow import _validation_errors
    book,card,candidate,assets=scoped_ready(db_session)
    for value in (None,'',' '):
        payload=copy.deepcopy(card.draft_payload)
        payload['content']['usages'][0]['example']['reading']=value
        card.draft_payload=payload
        assert not _validation_errors(card)
    del payload['content']['usages'][0]['example']['reading']
    card.draft_payload=payload
    assert not _validation_errors(card)
    payload['content']['reading']=''
    card.draft_payload=payload
    errors=_validation_errors(card)
    assert errors and any('语法标题 reading' in e for e in errors)
    assert all(len(e)<180 for e in errors)


def test_workflow_projects_exam_evidence_from_current_saved_source_without_filling_missing_fields(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    for frequency in ({'count':3},{'sources':['N5-2017.7真题']},{'count':0,'sources':['N1-2020.12真题']}):
        payload=copy.deepcopy(card.draft_payload)
        payload['source']['exam_frequency']=frequency
        card.draft_payload=payload;db_session.commit()
        row=grammar_issues(db_session,book,card_id=card.id)['items'][0]
        assert row['exam_frequency']==frequency
        assert db_session.get(Card,card.id).draft_payload['source']['exam_frequency']==frequency
