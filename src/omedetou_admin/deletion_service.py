from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .models import (Card, ImportBatch, ImportConflict, ProcessingJob, JobStatus,
    ConnectionCandidate, ConnectionGenerationJob, ConnectionRawCandidate, ConnectionExercise,
    ConnectionExerciseVersion, ConnectionPublication, ConnectionReviewIssue,
    AudioAsset, AudioJobItem, AudioJob, AudioJobStatus, AudioJobItemStatus, Textbook, GrammarRelease)


class DeletionService:
    def __init__(self, session: Session, backup_root: Path):
        self.session = session
        self.backup_root = backup_root / "deletions"

    def _dependencies(self, cards):
        ids=[card.id for card in cards]
        candidates=list(self.session.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id.in_(ids)))) if ids else []
        candidate_ids=[c.id for c in candidates]
        jobs=list(self.session.scalars(select(ConnectionGenerationJob).where(ConnectionGenerationJob.candidate_id.in_(candidate_ids)))) if candidate_ids else []
        keys=[c.source_usage_key for c in candidates]
        exercises=list(self.session.scalars(select(ConnectionExercise).where(ConnectionExercise.source_usage_key.in_(keys)))) if keys else []
        exercise_ids=[e.id for e in exercises]
        assets=list(self.session.scalars(select(AudioAsset).where(AudioAsset.card_id.in_(ids)))) if ids else []
        asset_ids=[a.id for a in assets]
        items=list(self.session.scalars(select(AudioJobItem).where(AudioJobItem.asset_id.in_(asset_ids)))) if asset_ids else []
        return {'grammar_releases':list(self.session.scalars(select(GrammarRelease).where(GrammarRelease.card_id.in_(ids)))) if ids else [],'connection_candidates':candidates,'connection_generation_jobs':jobs,
            'connection_raw_candidates':list(self.session.scalars(select(ConnectionRawCandidate).where(ConnectionRawCandidate.job_id.in_([j.id for j in jobs])))) if jobs else [],
            'connection_exercises':exercises,
            'connection_exercise_versions':list(self.session.scalars(select(ConnectionExerciseVersion).where(ConnectionExerciseVersion.exercise_id.in_(exercise_ids)))) if exercise_ids else [],
            'connection_publications':list(self.session.scalars(select(ConnectionPublication).where(ConnectionPublication.exercise_id.in_(exercise_ids)))) if exercise_ids else [],
            'connection_review_issues':list(self.session.scalars(select(ConnectionReviewIssue).where(ConnectionReviewIssue.exercise_id.in_(exercise_ids)))) if exercise_ids else [],
            'audio_assets':assets,'audio_job_items':items,
            'audio_jobs':list(self.session.scalars(select(AudioJob).where(AudioJob.id.in_({i.job_id for i in items})))) if items else []}

    def _ensure_idle(self, cards, batch=None):
        batches=[batch] if batch else [self.session.get(ImportBatch,c.import_batch_id) for c in cards if c.import_batch_id]
        for item in batches:
            job=self.session.get(ProcessingJob,item.processing_job_id) if item and item.processing_job_id else None
            if job and job.status in {JobStatus.QUEUED,JobStatus.PARSING,JobStatus.GENERATING,JobStatus.VALIDATING}:
                raise ValueError('资料仍在处理中，请完成后再删除')
        related=self._dependencies(cards)
        if any(j.status in {'queued','generating'} for j in related['connection_generation_jobs']):
            raise ValueError('接续练习仍在处理中，请完成后再删除')
        running={j.id for j in related['audio_jobs'] if j.status in {AudioJobStatus.QUEUED,AudioJobStatus.RUNNING}}
        if any(i.job_id in running and i.status in {AudioJobItemStatus.QUEUED,AudioJobItemStatus.GENERATING} for i in related['audio_job_items']):
            raise ValueError('音频仍在处理中，请完成后再删除')

    def _delete_dependencies(self, cards):
        related=self._dependencies(cards)
        for item in related['audio_job_items']:
            self.session.delete(item)
        self.session.flush()
        for asset in related['audio_assets']:
            self.session.delete(asset)
        for candidate in related['connection_candidates']:
            self.session.delete(candidate)
        self.session.flush()

    def _backup(self, label: str, cards: list[Card]) -> Path:
        self.backup_root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = self.backup_root / f"{label}-{stamp}.json"
        content = {
            "deleted_at": datetime.now(timezone.utc).isoformat(),
            "cards": [{"id": card.id, "workflow_status": card.workflow_status.value, "original_payload": card.original_payload, "draft_payload": card.draft_payload, "published_payload": card.published_payload, "versions": [{"version_number": v.version_number, "action": v.action, "payload": v.payload} for v in card.versions], "issues": [{"type": issue.issue_type, "message": issue.message, "blocking": issue.blocking, "resolved": issue.resolved} for issue in card.issues]} for card in cards],
            'dependencies':{name:[{column.name:getattr(row,column.name) for column in row.__table__.columns} for row in rows] for name,rows in self._dependencies(cards).items()},
        }
        path.write_text(json.dumps(content, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        return path

    def delete_card(self, card_id: str) -> dict:
        card = self.session.get(Card, card_id)
        if card is None:
            raise KeyError(card_id)
        self._ensure_idle([card])
        path = self._backup(f"card-{card_id}", [card])
        self._delete_dependencies([card])
        self.session.execute(delete(ImportConflict).where(ImportConflict.card_id == card_id))
        self.session.delete(card)
        self.session.commit()
        return {"deleted_cards": 1, "backup_path": str(path)}

    def delete_batch(self, batch_id: int) -> dict:
        batch = self.session.get(ImportBatch, batch_id)
        if batch is None or batch.deleted_at is not None:
            raise KeyError(batch_id)
        claimed=self.session.execute(update(ImportBatch).where(ImportBatch.id==batch_id,ImportBatch.deleted_at.is_(None)).values(filename=ImportBatch.filename)).rowcount
        if not claimed:
            raise KeyError(batch_id)
        cards = list(self.session.scalars(select(Card).where(Card.import_batch_id == batch_id)))
        from .textbooks import book_scope
        scopes={book_scope(c.published_payload or c.draft_payload) for c in cards}
        job=self.session.get(ProcessingJob,batch.processing_job_id) if batch.processing_job_id else None
        book=self.session.get(Textbook,job.textbook_id) if job and job.textbook_id else None
        if (book and book.owner_user_id) or self.session.scalar(select(Textbook.id).where(Textbook.scope_title.in_(scopes),Textbook.owner_user_id.is_not(None)).limit(1)):
            raise ValueError('用户材料请使用任务记录中的“移除材料”入口，以保留学习历史')
        self._ensure_idle(cards,batch)
        path = self._backup(f"batch-{batch_id}", cards)
        self._delete_dependencies(cards)
        if cards:
            ids = [card.id for card in cards]
            self.session.execute(delete(ImportConflict).where(ImportConflict.card_id.in_(ids)))
            for card in cards:
                self.session.delete(card)
        batch.deleted_at = datetime.now(timezone.utc)
        self.session.commit()
        return {"deleted_cards": len(cards), "backup_path": str(path)}
