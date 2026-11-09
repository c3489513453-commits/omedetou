from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import inspect

from omedetou_admin.models import JobStatus, ProcessingJob, SourceFile
from omedetou_admin.repositories import ProcessingRepository
from omedetou_admin.schemas import ProcessingJobCreate


def test_processing_migration_uses_media_type_and_job_contract(db_session) -> None:
    inspector = inspect(db_session.get_bind())
    source_columns = {column["name"] for column in inspector.get_columns("source_files")}
    job_columns = {column["name"] for column in inspector.get_columns("processing_jobs")}

    assert "media_type" in source_columns
    assert "document_type" not in source_columns
    assert {"document_title", "book_title", "declared_level", "xmind_lesson_path", "pipeline_version", "task_key", "result_summary"} <= job_columns


def test_processing_job_accepts_separate_textbook_name() -> None:
    request = ProcessingJobCreate(source_file_id=1, document_title="N2 第81页", book_title=" 蓝宝书 ", document_type="ordinary_pdf")
    assert request.book_title == "蓝宝书"
    assert request.document_title == "N2 第81页"
    with pytest.raises(ValidationError, match="教材名称不能为空"):
        ProcessingJobCreate(source_file_id=1, document_title="N2 第81页", book_title=" ", document_type="ordinary_pdf")


@pytest.mark.parametrize("level", [None, "N1", "N2", "N3", "N4", "N5"])
def test_processing_job_create_accepts_supported_levels(level: str | None) -> None:
    request = ProcessingJobCreate(
        source_file_id=1,
        document_title="扫描教材",
        document_type="scanned_pdf" if level else "ordinary_pdf",
        pdf_start=1 if level else None,
        pdf_end=10 if level else None,
        declared_level=level,
    )
    assert request.declared_level == level


def test_processing_job_create_rejects_unknown_level() -> None:
    with pytest.raises(ValidationError):
        ProcessingJobCreate(
            source_file_id=1,
            document_title="扫描教材",
            document_type="scanned_pdf",
            pdf_start=1,
            pdf_end=10,
            declared_level="N0",
        )


def test_xmind_job_requires_lesson_path_and_pdf_rejects_it() -> None:
    with pytest.raises(ValidationError, match="课次"):
        ProcessingJobCreate(source_file_id=1, document_title="综合2", document_type="xmind")
    request = ProcessingJobCreate(
        source_file_id=1, document_title="综合2 第三课", document_type="xmind",
        xmind_lesson_path=["综合2", "第三课"],
    )
    assert request.xmind_lesson_path == ["综合2", "第三课"]
    with pytest.raises(ValidationError, match="XMind"):
        ProcessingJobCreate(
            source_file_id=1, document_title="普通资料", document_type="ordinary_pdf",
            xmind_lesson_path=["综合2", "第三课"],
        )


def test_find_reusable_returns_only_successful_matching_job(db_session) -> None:
    source = SourceFile(
        filename="book.pdf",
        stored_path="uploads/hash/source.pdf",
        sha256="a" * 64,
        media_type="application/pdf",
        size_bytes=123,
    )
    db_session.add(source)
    db_session.flush()
    now = datetime.now(timezone.utc)
    jobs = [
        ProcessingJob(source_file_id=source.id, status=JobStatus.FAILED, document_type="scanned_pdf", document_title="失败", declared_level="N1", pipeline_version="1.0", task_key="same", result_summary={}, artifact_paths={}, created_at=now, updated_at=now),
        ProcessingJob(source_file_id=source.id, status=JobStatus.COMPLETED, document_type="scanned_pdf", document_title="完成", declared_level="N1", pipeline_version="1.0", task_key="same", result_summary={}, artifact_paths={}, created_at=now, updated_at=now),
        ProcessingJob(source_file_id=source.id, status=JobStatus.WAITING_REVIEW, document_type="scanned_pdf", document_title="待复核", declared_level="N1", pipeline_version="1.0", task_key="review", result_summary={}, artifact_paths={}, created_at=now, updated_at=now),
    ]
    db_session.add_all(jobs)
    db_session.commit()

    repository = ProcessingRepository(db_session)
    assert repository.find_reusable("same").document_title == "完成"
    assert repository.find_reusable("review").document_title == "待复核"
    assert repository.find_reusable("missing") is None
