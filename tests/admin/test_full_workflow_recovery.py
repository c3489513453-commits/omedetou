import copy
import json
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from omedetou_admin.automatic_content import processing_workflow
from omedetou_admin.connection_jobs import ConnectionJobService
from omedetou_admin.connection_service import ConnectionExerciseService
from omedetou_admin.models import Card, ImportBatch, JobStatus, ProcessingJob, SourceFile
from omedetou_admin.processing_pipeline import ProcessingPipeline
from omedetou_admin.processing_service import ProcessingService
from omedetou_admin.schemas import ProcessingJobCreate
from omedetou_admin.textbook_workflow import retry_textbook
from test_connection_jobs import FakeDify, published_candidate
from test_processing_pipeline import final_candidate


def automatic_job(db, title):
    source = SourceFile(filename="book.pdf", stored_path="book.pdf", sha256="a" * 64,
                        media_type="application/pdf", size_bytes=3)
    db.add(source)
    db.commit()
    return ProcessingService(db).create_job(source.id, ProcessingJobCreate(
        source_file_id=source.id, document_title=title, book_title=title,
        document_type="ordinary_pdf", auto_complete=True,
    ))[0]


def test_automatic_job_stays_active_until_downstream_scheduling_finishes(db_session, runtime_root):
    job_id = automatic_job(db_session, "公共自动教材").id
    factory = sessionmaker(bind=db_session.get_bind())
    observed = []

    class Adapter:
        def prepare(self, job, source, output):
            path = output / "intermediate.json"
            path.write_text(json.dumps({
                "envelope_version": "1.1", "document": {"title": "测试资料", "type": "ordinary_pdf"},
                "extraction_method": "mineru_text", "blocks": [], "warnings": [],
            }), encoding="utf-8")
            return path

    class Dify:
        def run(self, *args):
            return json.dumps(final_candidate(), ensure_ascii=False)

    def observe_scheduling(textbook_id):
        # A separate request can see this commit while downstream queues are
        # still empty. It must keep polling rather than report a terminal state.
        with factory() as db:
            job = db.get(ProcessingJob, job_id)
            assert job.textbook_id == textbook_id
            assert job.status == JobStatus.VALIDATING
            assert db.scalar(select(Card)).published_payload is not None
            observed.append(processing_workflow(db, job)["status"])

    pipeline = ProcessingPipeline(factory, runtime_root, Dify(), {"ordinary_pdf": Adapter()},
                                  private_publication_handler=observe_scheduling)
    pipeline.run(job_id)
    assert observed == ["validating"]
    with factory() as db:
        assert db.get(ProcessingJob, job_id).status == JobStatus.COMPLETED
        from omedetou_admin.models import GrammarRelease
        release=db.scalar(select(GrammarRelease))
        assert release is not None and release.auto_release is True


def test_explicit_full_retry_regenerates_a_deleted_automatic_connection(db_session):
    db = db_session
    candidate = published_candidate(db)
    card = db.get(Card, candidate.card_id)
    payload = copy.deepcopy(card.published_payload)
    payload["content"]["usages"] = payload["content"]["usages"][:1]
    card.published_payload = payload
    source = payload["source"]
    scope = source.get("book_title") or source["display"]
    job = automatic_job(db, scope)
    job.status = JobStatus.COMPLETED
    batch = ImportBatch(filename="book.pdf", kind="processing", processing_job_id=job.id)
    db.add(batch)
    db.flush()
    card.import_batch_id = batch.id
    db.commit()

    dify = FakeDify()
    service = ConnectionJobService(db, dify)
    original_job_id = service.enqueue([candidate.id]).job_ids[0]
    assert service.run_next().status == "persisted"
    exercise = candidate.exercise
    assert exercise.status == "published"
    ConnectionExerciseService(db).delete(exercise.id)
    assert candidate.status == "eligible" and candidate.exercise is None

    queued = []
    factory = sessionmaker(bind=db.get_bind())
    app = SimpleNamespace(state=SimpleNamespace(
        session_factory=factory, connection_dify_client=dify,
        secret_store=SimpleNamespace(get_dify_key=lambda: None, get_connection_dify_key=lambda: "configured"),
        connection_job_runner=SimpleNamespace(enqueue=queued.append),
        job_runner=SimpleNamespace(enqueue=lambda job_id: None),
    ))
    with patch("omedetou_admin.private_audio.enqueue_private_audio", return_value=[]):
        result = retry_textbook(app, job.textbook_id)
    assert result["resumed"]["connections"] == 1
    assert len(queued) == 1 and queued[0] != original_job_id
    db.expire_all()
    assert service.get(original_job_id).status == "persisted"
    assert service.get(queued[0]).status == "queued"
    assert service.run_next().status == "persisted"
    assert candidate.exercise.status == "published"
    assert dify.calls == 2
