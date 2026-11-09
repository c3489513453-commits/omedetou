from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .models import LearningDaySummary, LearningUser, PracticeSession, PracticeSessionItem, UserWrongAnswer


SHANGHAI = timezone(timedelta(hours=8), "Asia/Shanghai")
DEFAULT_LEARNING_USER_ID = "default"


class PracticeProgressError(ValueError):
    pass


class PracticeService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_or_create_session(
        self,
        user_id: str,
        practice_type: str,
        level: str | None,
        question_ids: list[str],
        *,
        now: datetime | None = None,
        book_title: str | None = None,
        levels: list[str] | None = None,
    ) -> PracticeSession:
        if practice_type not in {"meaning", "connection"}:
            raise PracticeProgressError("unsupported practice type")
        valid_levels = {"N1", "N2", "N3", "N4", "N5"}
        scope_key = None
        if book_title is not None:
            book_title = book_title.strip()
            if not book_title or len(book_title)>512 or any(item not in valid_levels for item in (levels or [])):
                raise PracticeProgressError('invalid textbook scope')
            levels = sorted(set(levels or []))
            scope_key = hashlib.sha256(json.dumps([book_title,levels],ensure_ascii=False).encode()).hexdigest()
            level = ','.join(levels) or 'ALL'
        elif level not in valid_levels:
            raise PracticeProgressError("unsupported JLPT level")
        ordered_ids = list(dict.fromkeys(str(item) for item in question_ids if str(item)))
        if not ordered_ids:
            raise PracticeProgressError("practice session needs questions")
        timestamp = self._utc(now)
        self._ensure_user(user_id)
        active = self.session.scalar(
            select(PracticeSession)
            .where(
                PracticeSession.user_id == user_id,
                PracticeSession.practice_type == practice_type,
                PracticeSession.level == level,
                PracticeSession.scope_key == scope_key,
                PracticeSession.status == "active",
            )
            .order_by(PracticeSession.started_at.desc())
        )
        if active is not None:
            current = set(ordered_ids)
            for item in active.items:
                if item.status == "pending" and item.question_id not in current:
                    item.status = "removed"
                    item.removal_reason = "no_longer_published"
                elif scope_key is not None and item.status == 'removed' and item.question_id in current:
                    item.status = 'pending'
                    item.removal_reason = None
            if scope_key is not None:
                existing = {item.question_id for item in active.items}
                position = max((item.position for item in active.items), default=-1) + 1
                for question_id in ordered_ids:
                    if question_id not in existing:
                        active.items.append(PracticeSessionItem(question_id=question_id, position=position))
                        position += 1
            active.last_activity_at = timestamp
            self.session.flush()
            return active
        fingerprint = hashlib.sha256(json.dumps(ordered_ids, ensure_ascii=False).encode("utf-8")).hexdigest()
        created = PracticeSession(
            id=uuid4().hex,
            user_id=user_id,
            practice_type=practice_type,
            level=level,
            scope_key=scope_key,
            book_title=book_title,
            selected_levels=levels,
            status="active",
            content_fingerprint=fingerprint,
            started_at=timestamp,
            last_activity_at=timestamp,
            items=[PracticeSessionItem(question_id=question_id, position=index) for index, question_id in enumerate(ordered_ids)],
        )
        self.session.add(created)
        self.session.flush()
        return created

    def record_wrong(self, session_id: str, question_id: str, *, now: datetime | None = None) -> PracticeSessionItem:
        practice = self.session.get(PracticeSession, session_id)
        if practice is None or practice.status != "active":
            raise PracticeProgressError("active practice session not found")
        item = next((candidate for candidate in practice.items if candidate.question_id == question_id), None)
        if item is None or item.status == "removed":
            raise PracticeProgressError("practice question not found")
        timestamp = self._utc(now)
        changed = self.session.execute(update(PracticeSessionItem).where(
            PracticeSessionItem.id == item.id, PracticeSessionItem.status == "pending",
            PracticeSessionItem.first_wrong_at.is_(None),
        ).values(first_wrong_at=timestamp)).rowcount
        if changed:
            self._record_wrong_answer(practice, question_id, timestamp)
            practice.last_activity_at = timestamp
        self.session.refresh(item)
        self.session.flush()
        return item

    def complete_question(self, session_id: str, question_id: str, completed_at: datetime | None = None, *, is_correct: bool = True) -> PracticeSessionItem:
        practice = self.session.get(PracticeSession, session_id)
        if practice is None or practice.status != "active":
            raise PracticeProgressError("active practice session not found")
        item = next((candidate for candidate in practice.items if candidate.question_id == question_id), None)
        if item is None or item.status == "removed":
            raise PracticeProgressError("practice question not found")
        if item.status == "completed":
            return item
        timestamp = self._utc(completed_at)
        if not is_correct:
            self.record_wrong(session_id, question_id, now=timestamp)
        item.status = "completed"
        item.completed_at = timestamp
        practice.last_activity_at = timestamp
        local_date = timestamp.astimezone(SHANGHAI).date()
        summary = self.session.scalar(
            select(LearningDaySummary).where(
                LearningDaySummary.user_id == practice.user_id,
                LearningDaySummary.local_date == local_date,
            )
        )
        if summary is None:
            summary = LearningDaySummary(
                user_id=practice.user_id,
                local_date=local_date,
                completed_questions=0,
                qualified_by_count=False,
                qualified_by_reward=False,
                last_learning_at=timestamp,
            )
            self.session.add(summary)
        summary.completed_questions += 1
        summary.last_learning_at = timestamp
        if summary.completed_questions >= 30:
            summary.qualified_by_count = True
            summary.first_qualified_at = summary.first_qualified_at or timestamp
        self.session.flush()
        return item

    def _record_wrong_answer(self, practice: PracticeSession, question_id: str, timestamp: datetime) -> None:
        identity = {"user_id": practice.user_id, "practice_type": practice.practice_type}
        if practice.practice_type == "meaning":
            card_id, separator, usage = question_id.rpartition("::")
            if not separator or not card_id or not usage.isascii() or not usage.isdecimal():
                raise PracticeProgressError("invalid meaning question identity")
            identity.update(card_id=card_id, usage_index=int(usage))
        else:
            identity["exercise_id"] = question_id
        wrong = self.session.scalar(select(UserWrongAnswer).filter_by(**identity))
        if wrong is None:
            self.session.add(UserWrongAnswer(**identity, first_attempt_correct=False, wrong_count=1,
                                            created_at=timestamp, updated_at=timestamp))
        else:
            wrong.wrong_count += 1
            wrong.updated_at = timestamp
            wrong.resolved_at = None

    def complete_session(self, session_id: str, completed_at: datetime | None = None) -> PracticeSession:
        practice = self.session.get(PracticeSession, session_id)
        if practice is None:
            raise PracticeProgressError("practice session not found")
        if practice.status == "completed":
            return practice
        if any(item.status == "pending" for item in practice.items):
            raise PracticeProgressError("practice session still has pending questions")
        timestamp = self._utc(completed_at)
        practice.status = "completed"
        practice.completed_at = timestamp
        practice.last_activity_at = timestamp
        self.session.flush()
        return practice

    def _ensure_user(self, user_id: str) -> LearningUser:
        user = self.session.get(LearningUser, user_id)
        if user is None:
            user = LearningUser(id=user_id)
            self.session.add(user)
            self.session.flush()
        return user

    @staticmethod
    def _utc(value: datetime | None) -> datetime:
        current = value or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise PracticeProgressError("timestamp must include timezone")
        return current.astimezone(timezone.utc)
