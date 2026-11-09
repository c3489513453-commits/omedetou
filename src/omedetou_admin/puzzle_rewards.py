from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import secrets
from typing import Callable, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import LearningDaySummary, PracticeSession, Puzzle, PuzzlePiece, PuzzleReward, PuzzleVersion, UserPuzzleProgress
from .practice_service import SHANGHAI


@dataclass(frozen=True)
class RewardResult:
    status: str
    piece_id: str | None = None
    acquired_count: int = 0


def issue_reward_for_completed_session(
    db: Session,
    session_id: str,
    completed_at: datetime,
    chooser: Callable[[Sequence[PuzzlePiece]], PuzzlePiece] | None = None,
) -> RewardResult:
    practice = db.get(PracticeSession, session_id)
    if practice is None or practice.status != "completed":
        raise ValueError("completed practice session not found")
    existing_reward = db.scalar(select(PuzzleReward).where(PuzzleReward.practice_session_id == session_id))
    if existing_reward is not None:
        count = db.scalar(select(UserPuzzleProgress.acquired_count).where(UserPuzzleProgress.user_id == practice.user_id, UserPuzzleProgress.year_month == existing_reward.year_month)) or 0
        return RewardResult("awarded", existing_reward.piece_id, count)
    if practice.reward_result is not None:
        return RewardResult(practice.reward_result)

    local_date = completed_at.astimezone(SHANGHAI).date()
    year_month = local_date.strftime("%Y-%m")
    daily = db.scalar(select(PuzzleReward).where(PuzzleReward.user_id == practice.user_id, PuzzleReward.local_date == local_date))
    if daily is not None:
        return _remember(practice, completed_at, RewardResult("already_claimed_today"), db)

    version = db.scalar(
        select(PuzzleVersion)
        .join(Puzzle)
        .where(
            Puzzle.year_month == year_month,
            PuzzleVersion.status == "published",
            PuzzleVersion.published_at.is_not(None),
            PuzzleVersion.published_at <= completed_at,
        )
        .order_by(PuzzleVersion.version_number.desc())
    )
    if version is None or len(version.pieces) != 25:
        return _remember(practice, completed_at, RewardResult("month_unavailable"), db)

    progress = db.scalar(select(UserPuzzleProgress).where(UserPuzzleProgress.user_id == practice.user_id, UserPuzzleProgress.year_month == year_month))
    if progress is None:
        progress = UserPuzzleProgress(user_id=practice.user_id, year_month=year_month, puzzle_version_id=version.id, acquired_count=0)
        db.add(progress)
        db.flush()
    acquired = set(db.scalars(select(PuzzleReward.piece_id).where(PuzzleReward.user_id == practice.user_id, PuzzleReward.year_month == year_month)))
    remaining = [piece for piece in version.pieces if piece.piece_id not in acquired]
    if not remaining or progress.acquired_count >= 25:
        return _remember(practice, completed_at, RewardResult("month_completed", acquired_count=25), db)
    selected = (chooser or secrets.choice)(remaining)
    db.add(PuzzleReward(user_id=practice.user_id, local_date=local_date, year_month=year_month, puzzle_version_id=version.id, piece_id=selected.piece_id, practice_session_id=practice.id, awarded_at=completed_at))
    progress.acquired_count += 1
    if progress.acquired_count >= 25:
        progress.completed_at = completed_at
    summary = db.scalar(select(LearningDaySummary).where(LearningDaySummary.user_id == practice.user_id, LearningDaySummary.local_date == local_date))
    if summary is None:
        summary = LearningDaySummary(user_id=practice.user_id, local_date=local_date, completed_questions=0, qualified_by_count=False, qualified_by_reward=True, first_qualified_at=completed_at, last_learning_at=completed_at)
        db.add(summary)
    else:
        summary.qualified_by_reward = True
        summary.first_qualified_at = summary.first_qualified_at or completed_at
    result = RewardResult("awarded", selected.piece_id, progress.acquired_count)
    return _remember(practice, completed_at, result, db)


def _remember(practice: PracticeSession, checked_at: datetime, result: RewardResult, db: Session) -> RewardResult:
    practice.reward_checked_at = checked_at
    practice.reward_result = result.status
    db.flush()
    return result

