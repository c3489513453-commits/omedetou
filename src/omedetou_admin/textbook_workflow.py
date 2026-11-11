"""Resume a textbook's unfinished production without rebuilding learned content."""
from sqlalchemy import select
from .models import Card, ConnectionCandidate, ImportBatch, JobStatus, ProcessingJob, Textbook, WorkflowStatus


def reconcile_reviewed_imports(db, book_id=None):
    """Clear a failed import only when all of its cards were manually published."""
    jobs = db.scalars(select(ProcessingJob).where(ProcessingJob.status == JobStatus.FAILED, ProcessingJob.last_safe_stage == 'imported'))
    for job in jobs:
        if book_id and job.textbook_id != book_id:
            continue
        cards = list(db.scalars(select(Card).join(ImportBatch, Card.import_batch_id == ImportBatch.id).where(ImportBatch.processing_job_id == job.id)))
        if cards and not (job.result_summary or {}).get('conflicts') and all(card.workflow_status == WorkflowStatus.PUBLISHED and card.published_payload for card in cards):
            job.status = JobStatus.COMPLETED
            job.error_summary = None


def recover_upload_attempts(app):
    from .models import TextbookUploadAttempt
    with app.state.session_factory.begin() as db:
        for attempt in db.scalars(select(TextbookUploadAttempt).where(TextbookUploadAttempt.status == 'receiving')):
            attempt.status = 'failed'
            attempt.stage = 'interrupted'
            attempt.error_summary = '服务重启时上传尚未完成，请检查关联教材或让用户重新提交材料。'


def retry_textbook(app, textbook_id):
    from .connection_jobs import ConnectionJobService
    from .connection_repository import candidate_uses_current_publication
    from .textbooks import book_scope, enqueue_private_connections
    from .private_audio import enqueue_private_audio
    counts = {"parsing": 0, "connections": 0, "manual_review": 0, "input_blocked": 0}
    parse_ids, connection_ids = [], []
    with app.state.session_factory() as db:
        book = db.get(Textbook, textbook_id)
        if book is None:
            raise KeyError(textbook_id)
        reconcile_reviewed_imports(db, textbook_id)
        if app.state.secret_store.get_dify_key():
            for job in db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id == book.id)):
                from .textbook_materials import material_for_source
                material = material_for_source(db, book.id, job.source_file_id)
                if material and material.removed_at is not None:
                    continue
                from .input_checks import input_blocked
                if input_blocked(job):
                    counts['input_blocked'] += 1
                    continue
                if not book.owner_user_id and not job.auto_complete:
                    continue
                if job.status == JobStatus.FAILED and job.last_safe_stage == "imported":
                    counts["manual_review"] += 1
                elif job.status in (JobStatus.FAILED, JobStatus.QUEUED):
                    from .processing_service import prepare_processing_retry
                    prepare_processing_retry(job)
                    parse_ids.append(job.id)
        if app.state.secret_store.get_connection_dify_key():
            service = ConnectionJobService(db, app.state.connection_dify_client)
            for candidate in db.scalars(select(ConnectionCandidate)):
                card = db.get(Card, candidate.card_id)
                from .automatic_content import automatic_card
                if not automatic_card(db, card):
                    continue
                from .learning_modes import enabled
                if not enabled(card.published_payload, 'connection'):
                    continue
                if not candidate_uses_current_publication(candidate, card) or book_scope(card.published_payload) != book.scope_title:
                    continue
                failed = [job for job in candidate.generation_jobs if job.status == 'generation_failed']
                if candidate.status == 'generation_failed' and failed:
                    job = service.retry(max(failed, key=lambda job: job.id).id)
                    connection_ids.append(job.id)
                elif candidate.status == 'eligible' and candidate.exercise is None and any(job.status == 'persisted' for job in candidate.generation_jobs):
                    connection_ids.extend(service.enqueue([candidate.id], regenerate=True).job_ids)
        # Explicit recovery also completes already-generated valid results; no reparse.
        from .grammar_release import ensure_release,try_auto_release
        from .review_policy import blocking_issue
        from .automatic_content import automatic_card
        for card in db.scalars(select(Card).where(Card.workflow_status==WorkflowStatus.PUBLISHED,Card.published_payload.is_not(None))):
            if book_scope(card.published_payload)!=book.scope_title or not automatic_card(db,card):continue
            from .models import GrammarRelease
            record=db.get(GrammarRelease,card.id)
            if record and record.suspended:continue
            if any(card.draft_payload.get(key)!=card.published_payload.get(key) for key in ('content','source')) or any(blocking_issue(issue) for issue in card.issues):continue
            record=ensure_release(db,card,auto_release=True);record.prepared_version=card.version_number
            try_auto_release(db,card)
        db.commit()
    for job_id in parse_ids:
        app.state.job_runner.enqueue(job_id)
    for job_id in connection_ids:
        app.state.connection_job_runner.enqueue(job_id)
    enqueue_private_connections(app, textbook_id)
    audio = enqueue_private_audio(app, textbook_id, retry=True)
    counts.update(parsing=len(parse_ids), connections=len(connection_ids))
    return {"resumed": counts, "audio": audio, "message": "已恢复可重试任务；缺少服务配置时请先配置，内容校验问题请进入知识卡片修正。"}
