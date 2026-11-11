from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Card, ImportBatch, JobStatus, ProcessingJob, ReviewIssue


class CardRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, card_id: str) -> Card | None:
        return self.session.get(Card, card_id)

    def unresolved_blocking_issues(self, card_id: str) -> list[ReviewIssue]:
        statement = select(ReviewIssue).where(
            ReviewIssue.card_id == card_id,
            ReviewIssue.blocking.is_(True),
            ReviewIssue.resolved.is_(False),
        )
        from .review_policy import blocking_issue
        return [issue for issue in self.session.scalars(statement) if blocking_issue(issue)]


class ProcessingRepository:
    def __init__(self, session: Session):
        self.session = session

    def find_reusable(self, task_key: str) -> ProcessingJob | None:
        statement = (
            select(ProcessingJob)
            .where(
                ProcessingJob.task_key == task_key,
                ProcessingJob.status.in_([JobStatus.QUEUED, JobStatus.PARSING, JobStatus.GENERATING, JobStatus.VALIDATING, JobStatus.COMPLETED, JobStatus.WAITING_REVIEW]),
                ~ProcessingJob.id.in_(select(ImportBatch.processing_job_id).where(ImportBatch.deleted_at.is_not(None), ImportBatch.processing_job_id.is_not(None))),
            )
            .order_by(ProcessingJob.updated_at.desc(), ProcessingJob.id.desc())
        )
        return self.session.scalar(statement)
