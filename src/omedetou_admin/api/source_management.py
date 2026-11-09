from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Literal
from sqlalchemy import func, select

from ..deletion_service import DeletionService
from ..models import Card, ImportBatch, ProcessingJob, ReviewIssue, SourceFile


router = APIRouter(tags=["source-management"])


@router.get('/api/processing-records')
def unified_processing_records(request: Request, origin: Literal['local','user'] | None=None,
        owner_user_id: str | None=None, book_id: str | None=None, status: str | None=None,
        document_type: str | None=None, q: str | None=Query(None,max_length=512),
        page: int=Query(1,ge=1), page_size: int=Query(20,ge=1,le=100)):
    from ..processing_records import processing_records
    with request.app.state.session_factory() as db:
        return processing_records(db,origin=origin,owner_user_id=owner_user_id,book_id=book_id,status=status,
            document_type=document_type,q=q,page=page,page_size=page_size,
            configured=bool(request.app.state.secret_store.get_dify_key()),
            connection_configured=bool(request.app.state.secret_store.get_connection_dify_key()))


def _batch_view(session, batch: ImportBatch) -> dict:
    job = session.get(ProcessingJob, batch.processing_job_id) if batch.processing_job_id else None
    card_count = session.scalar(select(func.count()).select_from(Card).where(Card.import_batch_id == batch.id)) or 0
    issue_count = session.scalar(select(func.count()).select_from(ReviewIssue).join(Card).where(Card.import_batch_id == batch.id, ReviewIssue.resolved.is_(False))) or 0
    return {
        "id": batch.id, "filename": batch.filename, "kind": batch.kind,
        "card_count": card_count, "issue_count": issue_count, "created_at": batch.created_at,
        "pdf_start": job.pdf_start if job else None, "pdf_end": job.pdf_end if job else None,
        "declared_level": job.declared_level if job else None, "status": job.status.value if job else "imported",
    }


@router.get("/api/source-management")
def source_management(request: Request):
    with request.app.state.session_factory() as session:
        sources = []
        documents = defaultdict(lambda: {"title": "", "document_type": "", "card_count": 0, "file_versions": [], "records": []})
        for source in session.scalars(select(SourceFile).order_by(SourceFile.created_at.desc(), SourceFile.id.desc())):
            all_batches = list(session.scalars(select(ImportBatch).where(ImportBatch.source_file_id == source.id).order_by(ImportBatch.created_at.desc())))
            batches = [batch for batch in all_batches if batch.deleted_at is None]
            views = [_batch_view(session, batch) for batch in batches]
            sources.append({"id": source.id, "filename": source.filename, "document_type": source.media_type, "created_at": source.created_at, "card_count": sum(item["card_count"] for item in views), "batches": views})
            key = (source.media_type, Path(source.filename).stem.strip().casefold())
            board = documents[key]
            board["title"] = source.filename
            board["document_type"] = source.media_type
            board["file_versions"].append({"id": source.id, "sha256": source.sha256, "size_bytes": source.size_bytes, "uploaded_at": source.created_at})
            batch_by_job = {batch.processing_job_id: batch for batch in batches if batch.processing_job_id}
            deleted_job_ids = {batch.processing_job_id for batch in all_batches if batch.processing_job_id and batch.deleted_at is not None}
            jobs = session.scalars(select(ProcessingJob).where(ProcessingJob.source_file_id == source.id).order_by(ProcessingJob.created_at.desc())).all()
            represented_batches = set()
            for job in jobs:
                if job.status.value == "failed" or (job.id in deleted_job_ids and job.id not in batch_by_job):
                    continue
                batch = batch_by_job.get(job.id)
                if batch:
                    represented_batches.add(batch.id)
                    record = _batch_view(session, batch)
                    record["batch_id"] = batch.id
                else:
                    record = {"id": f"job-{job.id}", "batch_id": None, "kind": "processing", "card_count": 0, "issue_count": 0, "created_at": job.created_at, "status": job.status.value}
                record.update({"job_id": job.id, "document_title": job.document_title, "pdf_start": job.pdf_start, "pdf_end": job.pdf_end, "declared_level": job.declared_level, "lesson": job.xmind_lesson_path[-1] if job.xmind_lesson_path else None})
                board["records"].append(record)
            for batch, view in zip(batches, views):
                if batch.id not in represented_batches:
                    board["records"].append({**view, "batch_id": batch.id, "job_id": None, "document_title": batch.filename, "lesson": None})
            board["card_count"] += sum(item["card_count"] for item in views)
        document_views = [
            board
            for board in documents.values()
            if any(record["batch_id"] is not None for record in board["records"])
        ]
        for board in document_views:
            board["records"].sort(key=lambda item: item["created_at"], reverse=True)
        document_views.sort(key=lambda item: max(v["uploaded_at"] for v in item["file_versions"]), reverse=True)
        unattached = session.scalars(select(ImportBatch).where(ImportBatch.source_file_id.is_(None), ImportBatch.deleted_at.is_(None)).order_by(ImportBatch.created_at.desc())).all()
        return {"documents": document_views, "sources": sources, "unattached_batches": [_batch_view(session, batch) for batch in unattached]}


@router.delete("/api/import-batches/{batch_id}")
def delete_batch(batch_id: int, request: Request):
    try:
        with request.app.state.session_factory() as session:
            return DeletionService(session, request.app.state.settings.backup_root).delete_batch(batch_id)
    except KeyError as exc:
        raise HTTPException(404, "导入批次不存在") from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
