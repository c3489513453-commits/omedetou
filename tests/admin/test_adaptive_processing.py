"""One-stop jobs publish only capabilities that the source actually contains."""
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from omedetou_admin.audio_jobs import AudioJobRunner
from omedetou_admin.audio_storage import AudioStorage
from omedetou_admin.automatic_content import processing_workflow
from omedetou_admin.job_runner import JobRunner
from omedetou_admin.models import Card, ConnectionCandidate, GrammarRelease, JobStatus, LearningUser, ProcessingJob, SourceFile, Textbook
from omedetou_admin.private_audio import enqueue_private_audio
from omedetou_admin.processing_pipeline import ProcessingPipeline
from omedetou_admin.processing_service import ProcessingService
from omedetou_admin.schemas import ProcessingJobCreate
from omedetou_admin.textbooks import enqueue_private_connections
from test_audio_jobs import FakeEngine, copy_transcoder
from test_processing_pipeline import final_candidate


def run_import(db, root, candidate, *, private=False):
    if private:
        db.add(LearningUser(id='adaptive-owner', status='active'))
        db.flush()
    book = Textbook(id='adaptive-book', title='可用资料', scope_title='private:adaptive' if private else '可用资料',
                    owner_user_id='adaptive-owner' if private else None)
    source = SourceFile(filename='summary.pdf', stored_path='summary.pdf', sha256='e' * 64,
                        media_type='application/pdf', size_bytes=3)
    db.add_all([book, source]); db.commit()
    job, _ = ProcessingService(db).create_job(source.id, ProcessingJobCreate(
        source_file_id=source.id, textbook_id=book.id, document_title='测试资料',
        document_type='ordinary_pdf', auto_complete=True))
    factory = sessionmaker(bind=db.get_bind())
    audio_runner = AudioJobRunner(factory, FakeEngine(), AudioStorage(root / 'audio', copy_transcoder))
    connection_queue = []
    app = SimpleNamespace(state=SimpleNamespace(session_factory=factory,
        secret_store=SimpleNamespace(get_connection_dify_key=lambda: 'configured', get_dify_key=lambda: 'configured'),
        connection_dify_client=None, connection_job_runner=SimpleNamespace(enqueue=connection_queue.append),
        tts_engine=audio_runner.engine, audio_storage=audio_runner.storage, audio_job_runner=audio_runner))

    class Adapter:
        def prepare(self, job, source, output):
            path = output / 'intermediate.json'
            path.write_text(json.dumps({'document': {'title': '测试资料', 'type': 'ordinary_pdf'}, 'blocks': []}), encoding='utf-8')
            return path

    class Dify:
        def run(self, *args):
            return json.dumps(candidate, ensure_ascii=False)

    pipeline = ProcessingPipeline(factory, root, Dify(), {'ordinary_pdf': Adapter()},
        private_publication_handler=lambda bid: (enqueue_private_connections(app, bid), enqueue_private_audio(app, bid)))
    runner = JobRunner(factory, pipeline)
    runner.enqueue(job.id); runner.queue.put(None); runner._work()
    return factory, app, audio_runner, connection_queue, job.id


@pytest.mark.parametrize('private', [False, True])
def test_title_meaning_summary_releases_after_real_audio_job_without_connection_service(db_session, runtime_root, private):
    candidate = final_candidate()
    candidate['cards'][0]['review'].update(status='needs_review', issues=[
        '原资料仅有语法条目和中文释义，缺少例句、接续和搭配信息，无法生成语法匹配。'])
    frequency = {'count': 7, 'sources': ['N5-2017.7真题'], 'source_note': '原资料统计'}
    candidate['cards'][0]['source']['exam_frequency'] = frequency
    factory, app, audio, connections, job_id = run_import(db_session, runtime_root, candidate, private=private)
    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        assert job.status == JobStatus.COMPLETED, job.error_summary
        assert job.result_summary['capability_notes'][0]['issues']
        card = db.scalar(select(Card))
        assert card.published_payload['source']['learning_modes'] == ['cards', 'meaning', 'title_audio']
        assert card.published_payload['source']['exam_frequency'] == frequency
        assert db.get(GrammarRelease, card.id).live_snapshot is None
        assert processing_workflow(db, job, connection_configured=False)['status'] == 'processing'
        assert not list(db.scalars(select(ConnectionCandidate)))
    assert not connections
    audio.queue.put(None); audio._work()
    with factory() as db:
        card = db.scalar(select(Card)); release = db.get(GrammarRelease, card.id)
        assert release.auto_release and release.live_snapshot
        assert release.live_snapshot['connections'] == []
        assert set(release.live_snapshot['audio']) == {'title'}
        assert card.published_payload['content']['usages'][0]['example']['ja'] is None
        state = processing_workflow(db, db.get(ProcessingJob, job_id), connection_configured=False)
        assert state['status'] == 'ready'
        assert state['total'] == state['connection_count'] == 0
        assert state['audio_total'] == state['audio_count'] == 1


def test_mixed_usages_do_not_generate_unused_connections_and_retry_keeps_manual_policy(db_session, runtime_root):
    candidate = final_candidate()
    usage = deepcopy(candidate['cards'][0]['content']['usages'][0])
    usage.update(connection='名词＋例', example={'ja': 'これは例です。', 'zh': '这是例子。', 'grammar_matches': [{'surfaces': ['例']}]})
    candidate['cards'][0]['content']['usages'].append(usage)
    factory, app, audio, connections, job_id = run_import(db_session, runtime_root, candidate)
    with factory() as db:
        card = db.scalar(select(Card))
        assert card.published_payload['source']['learning_modes'] == ['cards', 'meaning', 'title_audio', 'example_audio']
        assert not list(db.scalars(select(ConnectionCandidate)))
    assert not connections
    audio.queue.put(None); audio._work()
    # Later manual choices are authoritative even if more facts are available.
    from omedetou_admin.card_service import CardService
    manual_modes = ['cards', 'title_audio', 'example_audio']
    with factory() as db:
        card = db.scalar(select(Card))
        draft = deepcopy(card.draft_payload)
        draft['source']['learning_modes'] = manual_modes
        service = CardService(db)
        service.save_draft(card.id, draft, card.version_number)
        service.publish(card.id)
    from omedetou_admin.textbook_workflow import retry_textbook
    retry_textbook(app, 'adaptive-book')
    assert not connections
    with factory() as db:
        card = db.scalar(select(Card))
        assert db.get(GrammarRelease, card.id).live_snapshot
        assert card.draft_payload['source']['learning_modes'] == manual_modes


def test_partial_success_releases_valid_sibling_and_records_reviewed_sibling_truthfully(db_session, runtime_root):
    candidate = final_candidate()
    incomplete = deepcopy(candidate['cards'][0])
    incomplete['content']['grammar'] = 'べつのれい'
    incomplete['content']['usages'][0]['meaning'] = None
    incomplete['review'].update(status='needs_review', issues=['原资料缺少含义'])
    candidate['cards'].append(incomplete)
    factory, app, audio, connections, job_id = run_import(db_session, runtime_root, candidate)
    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        assert job.status == JobStatus.FAILED
        assert job.result_summary['published'] == 1
        assert job.result_summary['review_candidates'] == 1
    audio.queue.put(None); audio._work()
    with factory() as db:
        cards = list(db.scalars(select(Card)))
        assert len(cards) == 2
        valid = next(card for card in cards if card.published_payload)
        assert db.get(GrammarRelease, valid.id).live_snapshot
        invalid = next(card for card in cards if not card.published_payload)
        assert invalid.draft_payload['content']['usages'][0]['meaning'] is None
        state = processing_workflow(db, db.get(ProcessingJob, job_id), connection_configured=False)
        assert state['status'] != 'ready'
        assert state['released_count'] == 1
        assert state['review_count'] == 1


def test_optional_absence_does_not_clear_real_review_problems(db_session, runtime_root):
    candidate = final_candidate()
    candidate['cards'][0]['review'].update(status='needs_review', issues=[
        '原资料缺少例句和接续信息', '语法含义识别不确定，需要人工核对'])
    factory, app, audio, connections, job_id = run_import(db_session, runtime_root, candidate)
    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        assert job.status == JobStatus.FAILED
        card = db.scalar(select(Card))
        assert card.published_payload is None
        assert any('不确定' in issue.message for issue in card.issues if not issue.resolved)
