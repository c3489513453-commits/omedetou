from __future__ import annotations

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import JobStatus, ProcessingJob, SourceFile, Textbook
from .repositories import ProcessingRepository
from .schemas import ProcessingJobCreate


PIPELINE_VERSION = "1.2-highlights-v1"


def empty_completed_job(job):
    summary = job.result_summary or {}
    return job.status == JobStatus.COMPLETED and summary.get('imported') == 0 and summary.get('card_count') == 0 and summary.get('conflicts', 0) == 0


def prepare_processing_retry(job):
    from .input_checks import input_blocked
    if input_blocked(job):
        raise ValueError('材料未通过输入检查或尚待管理员核对，请先核对输入内容，不能重复生成。')
    if empty_completed_job(job):
        from pathlib import Path
        from uuid import uuid4
        import shutil
        paths = dict(job.artifact_paths or {})
        for key in ('intermediate', 'candidate', 'final', 'review_candidates'):
            value = paths.pop(key, None)
            if value and Path(value).is_file():
                archive = Path(value).with_name(f'{key}-empty-{uuid4().hex}.json')
                shutil.copy2(value, archive)
                paths[f'previous_empty_{key}'] = str(archive)
        job.artifact_paths = paths
        job.last_safe_stage = None
    if job.last_safe_stage == 'imported':
        raise ValueError('内容已导入，请先在知识卡片中核对修正，避免重复导入')
    if job.last_safe_stage == 'generated':
        # A malformed response is not a reusable safe checkpoint.
        from pathlib import Path
        from uuid import uuid4
        import shutil
        paths = dict(job.artifact_paths or {})
        candidate = paths.pop('candidate', None)
        if candidate and Path(candidate).is_file():
            archive = Path(candidate).with_name(f'candidate-failed-{uuid4().hex}.json')
            shutil.copy2(candidate, archive)
            paths['failed_candidate'] = str(archive)
        paths.pop('final', None)
        job.artifact_paths = paths
        job.last_safe_stage = 'parsed'
    job.status = JobStatus.QUEUED
    job.error_summary = None


class ProcessingService:
    def __init__(self, session: Session):
        self.session = session
        self.repository = ProcessingRepository(session)

    @staticmethod
    def task_key(source_sha256: str, request: ProcessingJobCreate) -> str:
        identity = {
            "source_sha256": source_sha256,
            "document_type": request.document_type,
            "auto_complete": request.auto_complete,
            "book_title": request.book_title,
            "textbook_id": request.textbook_id,
            "coverage_levels": sorted(request.coverage_levels),
            "pdf_start": request.pdf_start,
            "pdf_end": request.pdf_end,
            "declared_level": request.declared_level,
            "xmind_lesson_path": request.xmind_lesson_path,
            "pipeline_version": PIPELINE_VERSION,
        }
        raw = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def create_job(
        self,
        source_id: int,
        request: ProcessingJobCreate,
        reprocess: bool = False,
        *, commit: bool = True,
    ) -> tuple[ProcessingJob, bool]:
        source = self.session.get(SourceFile, source_id)
        if source is None:
            raise KeyError(source_id)
        from .textbooks import sync_legacy_textbooks
        if request.textbook_id:
            textbook = self.session.get(Textbook, request.textbook_id)
            if textbook is None:
                raise ValueError("教材不存在")
        else:
            known = sync_legacy_textbooks(self.session)
            title = request.book_title or request.document_title
            textbook = known.get(title)
            if textbook is None:
                from uuid import uuid4
                from .textbooks import BLUE_DESCRIPTION
                textbook = Textbook(id=uuid4().hex, title=title, scope_title=title, listed=False, levels=request.coverage_levels, description=BLUE_DESCRIPTION if "蓝宝书" in title else "", color="#687e87")
                self.session.add(textbook); self.session.flush()
        request.book_title = textbook.scope_title
        request.textbook_id = textbook.id
        # Changing the production mode must not import the same pages twice.
        # Check source identity rather than source_file_id (the same bytes can
        # have been registered under multiple upload records).
        opposite = self.session.scalars(select(ProcessingJob).join(SourceFile,SourceFile.id==ProcessingJob.source_file_id).where(
            SourceFile.sha256==source.sha256,ProcessingJob.document_type==request.document_type,
            ProcessingJob.auto_complete != request.auto_complete))
        for existing in opposite:
            same_book=existing.textbook_id==textbook.id or existing.book_title==textbook.scope_title
            same_range=all(getattr(existing,field)==getattr(request,field) for field in ('pdf_start','pdf_end','declared_level','xmind_lesson_path'))
            if same_book and same_range:
                raise ValueError(f'相同资料和教材范围已存在任务 {existing.id}，不能切换生成模式重复导入；请从已有知识卡片继续审核或生成接续与音频')
        if request.coverage_levels:
            textbook.levels = sorted(set((textbook.levels or []) + request.coverage_levels))
        key = self.task_key(source.sha256, request)
        if not reprocess:
            reusable = self.repository.find_reusable(key)
            if reusable is not None:
                return reusable, True
        job = ProcessingJob(
            source_file_id=source.id,
            status=JobStatus.QUEUED,
            document_type=request.document_type,
            document_title=request.document_title,
            auto_complete=request.auto_complete,
            book_title=request.book_title,
            textbook_id=textbook.id,
            coverage_levels=request.coverage_levels,
            pdf_start=request.pdf_start,
            pdf_end=request.pdf_end,
            declared_level=request.declared_level,
            xmind_lesson_path=request.xmind_lesson_path,
            pipeline_version=PIPELINE_VERSION,
            task_key=key,
            artifact_paths={},
            result_summary={},
        )
        self.session.add(job)
        if commit:
            self.session.commit()
        else:
            self.session.flush()
        return job, False

    def list_jobs(self) -> list[ProcessingJob]:
        return list(self.session.scalars(select(ProcessingJob).order_by(ProcessingJob.created_at.desc(), ProcessingJob.id.desc())))

    def retry(self, job_id: int) -> ProcessingJob:
        job = self.session.get(ProcessingJob, job_id)
        if job is None:
            raise KeyError(job_id)
        if job.status != JobStatus.FAILED and not empty_completed_job(job):
            raise ValueError("只有失败或中断的任务可以重试")
        if empty_completed_job(job):
            from .models import Card, ImportBatch
            if self.session.scalar(select(Card.id).join(ImportBatch, Card.import_batch_id == ImportBatch.id).where(ImportBatch.processing_job_id == job.id).limit(1)):
                raise ValueError('该任务已有导入卡片，请在卡片管理中处理，不能按空任务重跑')
        prepare_processing_retry(job)
        self.session.commit()
        return job
