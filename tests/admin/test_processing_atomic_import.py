import copy
import json

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from omedetou_admin.card_service import CardService
from omedetou_admin.job_runner import JobRunner
from omedetou_admin.models import (
    Card, ImportBatch, JobStatus, LearningUser, ProcessingJob, SourceFile, Textbook,
)
from omedetou_admin.processing_pipeline import ProcessingPipeline
from omedetou_admin.processing_service import ProcessingService
from omedetou_admin.schemas import ProcessingJobCreate
from omedetou_admin.textbook_workflow import reconcile_reviewed_imports
from omedetou_admin.textbooks import textbook_item
from test_processing_pipeline import final_candidate


def private_pipeline(db, root, *, two_cards=False):
    db.add(LearningUser(id="atomic-owner", status="active"))
    db.flush()
    db.add(Textbook(id="atomic-book", title="私有教材", scope_title="private:atomic", owner_user_id="atomic-owner"))
    source = SourceFile(filename="book.pdf", stored_path="book.pdf", sha256="f" * 64,
                        media_type="application/pdf", size_bytes=3)
    db.add(source)
    db.commit()
    job, _ = ProcessingService(db).create_job(source.id, ProcessingJobCreate(
        source_file_id=source.id, document_title="测试资料", textbook_id="atomic-book",
        document_type="ordinary_pdf",
    ))
    factory = sessionmaker(bind=db.get_bind())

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
            candidate = final_candidate()
            if two_cards:
                second = copy.deepcopy(candidate["cards"][0])
                second["content"]["grammar"] = "べつのれい"
                candidate["cards"].append(second)
            return json.dumps(candidate, ensure_ascii=False)

    return factory, ProcessingPipeline(factory, root, Dify(), {"ordinary_pdf": Adapter()}), job.id


def test_crash_after_import_does_not_commit_cards_without_import_checkpoint(db_session, runtime_root, monkeypatch):
    factory, pipeline, job_id = private_pipeline(db_session, runtime_root)
    original = CardService.import_document

    def crash_after_import(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise KeyboardInterrupt("simulate process loss after importing cards")

    with monkeypatch.context() as patch:
        patch.setattr(CardService, "import_document", crash_after_import)
        with pytest.raises(KeyboardInterrupt):
            pipeline.run(job_id)

    JobRunner(factory, pipeline).recover_interrupted()
    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        assert (job.status, job.last_safe_stage) == (JobStatus.FAILED, "validated")
        assert db.scalar(select(func.count()).select_from(Card)) == 0
        assert db.scalar(select(func.count()).select_from(ImportBatch)) == 0
        ProcessingService(db).retry(job_id)

    pipeline.run(job_id)
    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        assert job.status == JobStatus.COMPLETED
        assert job.result_summary["conflicts"] == 0
        assert job.result_summary["published"] == 1
        assert db.scalar(select(func.count()).select_from(Card)) == 1


def test_crash_between_publications_keeps_partial_textbook_failed_until_reviewed(db_session, runtime_root, monkeypatch):
    factory, pipeline, job_id = private_pipeline(db_session, runtime_root, two_cards=True)
    original = CardService.publish
    calls = []

    def crash_on_second_publication(self, card_id):
        calls.append(card_id)
        if len(calls) == 2:
            raise KeyboardInterrupt("simulate process loss between card publications")
        return original(self, card_id)

    with monkeypatch.context() as patch:
        patch.setattr(CardService, "publish", crash_on_second_publication)
        with pytest.raises(KeyboardInterrupt):
            pipeline.run(job_id)

    JobRunner(factory, pipeline).recover_interrupted()
    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        cards = list(db.scalars(select(Card)))
        assert (job.status, job.last_safe_stage) == (JobStatus.FAILED, "imported")
        assert len(cards) == 2
        assert sum(card.published_payload is not None for card in cards) == 1
        book = db.get(Textbook, "atomic-book")
        assert textbook_item(db, book, configured=True)["ingestion_status"] == "failed"
        with pytest.raises(ValueError, match="内容已导入"):
            ProcessingService(db).retry(job_id)
        unpublished = next(card for card in cards if card.published_payload is None)
        CardService(db).publish(unpublished.id)
        reconcile_reviewed_imports(db, book.id)
        db.commit()
        assert job.status == JobStatus.COMPLETED
        assert db.scalar(select(func.count()).select_from(Card)) == 2
