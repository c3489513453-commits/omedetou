from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from omedetou_exercises.candidate import parse_candidate
from omedetou_exercises.morphology import analyze_sentence
from omedetou_exercises.validation import connection_prompt_highlights, ExerciseSource, finalize_candidate
from omedetou_exercises.fingerprints import fingerprint_source, semantic_context_fingerprint

from .models import (
    Card,
    ConnectionCandidate,
    ConnectionExercise,
    ConnectionExerciseVersion,
    ConnectionGenerationJob,
    ConnectionRawCandidate,
)
from .connection_repository import candidate_uses_current_publication


WORKFLOW_VERSION = "connection-exercise-v1"


def _input_fingerprint(candidate: ConnectionCandidate) -> str:
    return hashlib.sha256(json.dumps(candidate.source_fingerprints, sort_keys=True).encode()).hexdigest()


def _job_uses_current_source(session: Session, job: ConnectionGenerationJob) -> bool:
    item = job.candidate
    card = session.get(Card, item.card_id)
    if not candidate_uses_current_publication(item, card) or job.input_fingerprint != _input_fingerprint(item):
        return False
    try:
        current = fingerprint_source(card.published_payload, item.usage_index).as_dict()
        if any(item.source_fingerprints.get(key) != value for key, value in current.items()):
            return False
        context = item.source_fingerprints.get("context_fingerprint")
        if context is not None and context != semantic_context_fingerprint(card.published_payload, item.usage_index):
            return False
        if job.request_summary:
            old_context = {"content": {"usages": [{"meaning": job.request_summary.get("grammar_meaning_zh"), "example": {"reading": job.request_summary.get("example_reading"), "zh": job.request_summary.get("example_zh")}}]}}
            if semantic_context_fingerprint(old_context, 0) != semantic_context_fingerprint(card.published_payload, item.usage_index):
                return False
    except (IndexError, KeyError, TypeError):
        return False
    return session.scalar(select(ConnectionGenerationJob.id).where(ConnectionGenerationJob.candidate_id == item.id, ConnectionGenerationJob.id > job.id).limit(1)) is None


def reconcile_connection_generation_jobs(session: Session, *, dify_configured: bool = True) -> dict[str, int]:
    result = {"failed": 0, "requeued": 0}
    jobs = session.scalars(
        select(ConnectionGenerationJob).where(
            ConnectionGenerationJob.status.in_(("queued", "generating"))
        )
    ).all()
    for job in jobs:
        card = session.get(Card, job.candidate.card_id)
        if candidate_uses_current_publication(job.candidate, card) and not _job_uses_current_source(session, job):
            job.status = "generation_failed"
            job.error_summary = "来源已更新，请使用当前来源重新生成"
            result["failed"] += 1
        elif not dify_configured:
            job.status = "generation_failed"
            job.error_summary = "接续练习 Dify 尚未配置，请配置密钥后重试"
            job.candidate.status = "generation_failed"
            result["failed"] += 1
        elif not candidate_uses_current_publication(job.candidate, card):
            job.status = "generation_failed"
            job.error_summary = "来源知识卡片已不是当前发布状态"
            job.candidate.status = "stale"
            result["failed"] += 1
        elif job.status == "generating":
            job.status = "queued"
            job.candidate.status = "queued"
            result["requeued"] += 1
    session.commit()
    return result


@dataclass(frozen=True)
class BatchResult:
    job_ids: tuple[int, ...]


@dataclass(frozen=True)
class JobRunResult:
    job_id: int
    status: str


class ConnectionJobService:
    def __init__(self, session: Session, dify_client):
        self.session = session
        self.dify_client = dify_client

    def get(self, job_id: int) -> ConnectionGenerationJob:
        job = self.session.get(ConnectionGenerationJob, job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def retry(self, job_id: int) -> ConnectionGenerationJob:
        job = self.get(job_id)
        if job.status != "generation_failed":
            raise ValueError("只有生成失败的任务可以重试")
        card = self.session.get(Card, job.candidate.card_id)
        if not candidate_uses_current_publication(job.candidate, card) or not _job_uses_current_source(self.session, job):
            raise ValueError("只有当前已发布的知识卡片才能重试接续练习")
        reusable=[]
        for raw in job.raw_candidates:
            if raw.parsed_payload is not None:reusable.append(raw);continue
            # A valid cached candidate can be recovered after local validation fixes.
            try:
                parsed=parse_candidate(raw.raw_output)
                source,morphology=self._source(job.candidate)
                if finalize_candidate(source,parsed,morphology,workflow_version=job.workflow_version).valid:
                    raw.parsed_payload=parsed;reusable.append(raw)
            except (ValueError,KeyError,TypeError):pass
        job.raw_candidates[:]=reusable
        job.status = "queued"
        job.candidate.status = "queued"
        job.error_summary = None
        self.session.commit()
        return job

    def enqueue(self, candidate_ids: list[int], regenerate: bool = False) -> BatchResult:
        job_ids: list[int] = []
        for candidate_id in candidate_ids:
            item = self.session.get(ConnectionCandidate, candidate_id)
            if item is None:
                raise KeyError(candidate_id)
            card = self.session.get(Card, item.card_id)
            if not candidate_uses_current_publication(item, card):
                raise ValueError("只有当前已发布的知识卡片才能生成接续练习")
            input_fingerprint = _input_fingerprint(item)
            key = hashlib.sha256(f"{candidate_id}:{input_fingerprint}:{WORKFLOW_VERSION}".encode()).hexdigest()
            existing = self.session.scalar(select(ConnectionGenerationJob).where(ConnectionGenerationJob.idempotency_key == key))
            reusable = existing is not None and existing.status != "generation_failed" and not (item.exercise and item.exercise.status == "stale")
            if reusable and not regenerate:
                job_ids.append(existing.id)
                continue
            if regenerate or existing is not None:
                key = hashlib.sha256(f"{key}:{len(item.generation_jobs)}".encode()).hexdigest()
            job = ConnectionGenerationJob(
                candidate=item, idempotency_key=key, input_fingerprint=input_fingerprint,
                workflow_version=WORKFLOW_VERSION, status="queued", request_summary={},
            )
            item.status = "queued"
            self.session.add(job)
            self.session.flush()
            job_ids.append(job.id)
        self.session.commit()
        return BatchResult(tuple(job_ids))

    def _source(self, candidate: ConnectionCandidate) -> tuple[ExerciseSource, list]:
        card = self.session.get(Card, candidate.card_id)
        if card is None:
            raise ValueError("source card missing")
        if not candidate_uses_current_publication(candidate, card):
            raise ValueError("接续练习来源已不是当前发布版本")
        content = card.published_payload["content"]
        usage = content["usages"][candidate.usage_index]
        example = usage["example"]
        source = ExerciseSource(
            card_id=card.id, source_usage_key=candidate.source_usage_key,
            usage_index=candidate.usage_index, card_version=candidate.card_version,
            grammar=content["grammar"], connection=usage["connection"], sentence=example["ja"],
            sentence_reading=example.get("reading"), sentence_translation_zh=example.get("zh"),
            grammar_meaning_zh=usage.get("meaning"),
            highlights=example["highlights"], fingerprints=fingerprint_source(card.published_payload, candidate.usage_index).as_dict(),
        )
        return source, analyze_sentence(source.sentence)

    def _refresh_current_source(self, job: ConnectionGenerationJob) -> bool:
        self.session.refresh(job)
        self.session.refresh(job.candidate)
        card = self.session.get(Card, job.candidate.card_id)
        if card is not None:
            self.session.refresh(card)
            self.session.expire(card, ["versions"])
        return _job_uses_current_source(self.session, job)

    def _assert_current_source(self, job: ConnectionGenerationJob) -> None:
        if not self._refresh_current_source(job) or job.status not in {"queued", "generating"}:
            raise ValueError("来源已更新，请使用当前来源重新生成")

    def run_next(self) -> JobRunResult | None:
        job = self.session.scalar(select(ConnectionGenerationJob).where(ConnectionGenerationJob.status.in_(["queued", "generating"])).order_by(ConnectionGenerationJob.id))
        if job is None:
            return None
        try:
            self._assert_current_source(job)
            job.status = "generating"
            job.candidate.status = "generating"
            source, morphology = self._source(job.candidate)
            if not job.request_summary:
                job.request_summary = {
                    "card_id": source.card_id, "source_usage_key": source.source_usage_key,
                    "usage_index": source.usage_index, "card_version": source.card_version,
                    "grammar": source.grammar, "connection": source.connection, "example_ja": source.sentence,
                    "example_reading": source.sentence_reading, "example_zh": source.sentence_translation_zh,
                    "grammar_meaning_zh": source.grammar_meaning_zh,
                    "grammar_highlights": connection_prompt_highlights(source.grammar,source.sentence,source.highlights), "morphology": [asdict(item) for item in morphology],
                }
                job.last_safe_stage = "morphology_ready"
            # Do not keep a write transaction open while waiting on Dify, including resumes.
            self.session.commit()
            raw_record = job.raw_candidates[-1] if job.raw_candidates else None
            if raw_record is None:
                raw = self.dify_client.run(job.request_summary, f"connection-job-{job.id}")
                self._assert_current_source(job)
                raw_record = ConnectionRawCandidate(
                    job=job, raw_output=raw, parsed_payload=None,
                    schema_version="1.0", workflow_version=job.workflow_version,
                )
                self.session.add(raw_record)
                job.last_safe_stage = "dify_candidate_saved"
                self.session.commit()
            self._assert_current_source(job)
            source, morphology = self._source(job.candidate)
            parsed = parse_candidate(raw_record.raw_output)
            raw_record.parsed_payload = parsed
            final = finalize_candidate(source, parsed, morphology, workflow_version=job.workflow_version)
            if final.document is None:
                raise ValueError("; ".join(issue.message for issue in final.issues))
            self._assert_current_source(job)
            exercise = job.candidate.exercise
            if exercise is None:
                exercise = ConnectionExercise(
                    id=final.document["exercise_id"], source_usage_key=job.candidate.source_usage_key,
                    status="needs_review",
                )
                job.candidate.exercise = exercise
            next_version = len(exercise.versions) + 1
            exercise.versions.append(ConnectionExerciseVersion(
                version_number=next_version, payload=final.document,
                morphology_summary={"token_count": len(morphology)},
                validation_summary={"issues": [asdict(issue) for issue in final.issues]},
                action="generated",
            ))
            exercise.current_version_number = next_version
            exercise.status = "needs_review"
            exercise.stale_reason = None
            job.candidate.status = "needs_review"
            job.last_safe_stage = "persisted"
            job.status = "persisted"
            self.session.commit()
            from .textbooks import book_scope
            from .models import Textbook
            card = self.session.get(Card, job.candidate.card_id)
            scope = book_scope(card.published_payload)
            book = self.session.scalar(select(Textbook).where(Textbook.scope_title == scope))
            from .automatic_content import automatic_card
            if automatic_card(self.session,card):
                if any(issue.blocking for issue in final.issues):
                    raise ValueError("接续题未通过校验")
                from .connection_service import ConnectionExerciseService
                ConnectionExerciseService(self.session).approve_and_publish(exercise.id, exercise.current_version_number)
                from .grammar_release import try_auto_release
                try_auto_release(self.session,card)
                self.session.commit()
            return JobRunResult(job.id, job.status)
        except Exception as exc:
            self.session.rollback()
            job = self.get(job.id)
            still_current = self._refresh_current_source(job)
            job.status = "generation_failed"
            job.retry_count += 1
            job.error_summary = str(exc)
            if still_current:
                job.candidate.status = "generation_failed"
            self.session.commit()
            return JobRunResult(job.id, job.status)
