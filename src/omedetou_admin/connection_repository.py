from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from omedetou_exercises.eligibility import eligible_usage
from omedetou_exercises.fingerprints import fingerprint_source, source_usage_key, semantic_context_fingerprint

from .models import Card, CardVersion, ConnectionCandidate, WorkflowStatus, utc_now


def latest_published_version(card: Card) -> int | None:
    versions = [version.version_number for version in card.versions if version.action == "publish"]
    return max(versions, default=None)


def candidate_uses_current_publication(candidate: ConnectionCandidate, card: Card | None) -> bool:
    return bool(
        card is not None
        and card.workflow_status == WorkflowStatus.PUBLISHED
        and card.published_payload is not None
        and candidate.card_version == latest_published_version(card)
    )


class ConnectionCandidateRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, candidate_id: int) -> ConnectionCandidate:
        item = self.session.get(ConnectionCandidate, candidate_id)
        if item is None:
            raise KeyError(candidate_id)
        return item

    def _invalidate(self, item: ConnectionCandidate, *, current: bool) -> None:
        item.status = "eligible" if current else "stale"
        item.skip_reason = None
        if item.exercise is not None:
            item.exercise.status = "stale"
            item.exercise.stale_reason = "来源知识卡片的接续内容或语义上下文已更新"
            item.exercise.current_publication_id = None
            withdrawn_at = utc_now()
            for publication in item.exercise.publications:
                if publication.withdrawn_at is None:
                    publication.withdrawn_at = withdrawn_at
        for job in item.generation_jobs:
            if job.status in {"queued", "generating"}:
                job.status = "generation_failed"
                job.error_summary = "来源已更新，请使用当前来源重新生成"

    def _context_changed(self, existing: ConnectionCandidate, card: Card, usage_index: int) -> bool:
        old = self.session.scalar(select(CardVersion).where(
            CardVersion.card_id == card.id,
            CardVersion.version_number == existing.card_version,
            CardVersion.action == "publish",
        ))
        if old is None:
            return True
        try:
            return semantic_context_fingerprint(old.payload, existing.usage_index) != semantic_context_fingerprint(card.published_payload, usage_index)
        except (IndexError, KeyError, TypeError):
            return True

    def add_usage(self, card: Card, usage_index: int) -> ConnectionCandidate:
        result = eligible_usage(card, usage_index)
        if not result.eligible:
            raise ValueError(",".join(result.issues))
        published_version = latest_published_version(card)
        if published_version is None:
            raise ValueError("card_not_published")
        fingerprints = fingerprint_source(card.published_payload, usage_index)
        key = source_usage_key(card.id, fingerprints)
        existing = self.session.query(ConnectionCandidate).filter_by(source_usage_key=key).one_or_none()
        if existing is not None:
            # Startup on the same publication must not rewrite legacy fingerprints.
            publication_changed = existing.card_version != published_version
            changed = publication_changed and self._context_changed(existing, card, usage_index)
            if changed:
                self._invalidate(existing, current=True)
                existing.source_fingerprints = {**fingerprints.as_dict(), "context_fingerprint": semantic_context_fingerprint(card.published_payload, usage_index)}
            existing.card_version = published_version
            existing.usage_index = usage_index
            if publication_changed and existing.status in {"stale", "skipped"}:
                existing.status = "eligible"
                existing.skip_reason = None
            self.session.flush()
            return existing
        item = ConnectionCandidate(
            source_usage_key=key,
            card_id=card.id,
            usage_index=usage_index,
            card_version=published_version,
            status="eligible",
            source_fingerprints={**fingerprints.as_dict(), "context_fingerprint": semantic_context_fingerprint(card.published_payload, usage_index)},
            source_file_id=card.source_file_id,
            import_batch_id=card.import_batch_id,
        )
        self.session.add(item)
        self.session.flush()
        return item

    def sync_published_card(self, card: Card) -> list[ConnectionCandidate]:
        from .learning_modes import enabled
        published_version = latest_published_version(card)
        if published_version is None:
            return []
        created: list[ConnectionCandidate] = []
        for index in (range(len(card.published_payload.get("content", {}).get("usages", []))) if enabled(card.published_payload, 'connection') else []):
            try:
                created.append(self.add_usage(card, index))
            except ValueError:
                continue
        current_ids = {item.id for item in created}
        for item in self.session.query(ConnectionCandidate).filter_by(card_id=card.id):
            if item.id not in current_ids and item.card_version != published_version and item.status != "stale":
                self._invalidate(item, current=False)
        return created

    def skip(self, candidate_id: int, reason: str | None = None) -> ConnectionCandidate:
        item = self.get(candidate_id)
        item.status = "skipped"
        item.skip_reason = reason
        self.session.flush()
        return item

    def restore(self, candidate_id: int) -> ConnectionCandidate:
        item = self.get(candidate_id)
        item.status = "eligible"
        item.skip_reason = None
        self.session.flush()
        return item


def sync_existing_published_connection_candidates(session: Session) -> list[ConnectionCandidate]:
    repository = ConnectionCandidateRepository(session)
    synced: list[ConnectionCandidate] = []
    cards = session.scalars(
        select(Card).where(
            Card.workflow_status == WorkflowStatus.PUBLISHED,
            Card.published_payload.is_not(None),
        ).order_by(Card.id)
    ).all()
    for card in cards:
        synced.extend(repository.sync_published_card(card))
    session.commit()
    return synced
