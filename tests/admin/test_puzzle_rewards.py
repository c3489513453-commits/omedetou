from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from omedetou_admin.models import Base, LearningDaySummary, Puzzle, PuzzlePiece, PuzzleReward, PuzzleVersion, UserPuzzleProgress
from omedetou_admin.practice_service import PracticeService
from omedetou_admin.puzzle_rewards import issue_reward_for_completed_session


NOW = datetime(2026, 10, 8, 8, tzinfo=timezone.utc)


def db_and_round(question: str = "q1"):
    db = Session(create_engine("sqlite:///:memory:"))
    Base.metadata.create_all(db.bind)
    progress = PracticeService(db)
    practice = progress.get_or_create_session("default", "meaning", "N3", [question], now=NOW)
    progress.complete_question(practice.id, question, NOW)
    progress.complete_session(practice.id, NOW)
    return db, practice


def publish_month(db: Session, count: int = 25) -> PuzzleVersion:
    puzzle = Puzzle(name="October", year_month="2026-10")
    version = PuzzleVersion(version_number=1, status="published", source_path="source.png", master_path="master.webp", thumbnail_path="thumb.webp", manifest_path="manifest.json", crop={}, published_at=NOW - timedelta(minutes=1))
    version.pieces = [PuzzlePiece(piece_id=f"r{i // 5 + 1}c{i % 5 + 1}", row=i // 5, column=i % 5, image_path=f"p{i}.webp", edges={}) for i in range(count)]
    puzzle.versions.append(version)
    db.add(puzzle)
    db.flush()
    return version


def test_awards_chosen_remaining_piece_and_retry_is_stable() -> None:
    db, practice = db_and_round()
    publish_month(db)
    first = issue_reward_for_completed_session(db, practice.id, NOW, chooser=lambda pieces: pieces[-1])
    second = issue_reward_for_completed_session(db, practice.id, NOW, chooser=lambda pieces: pieces[0])
    assert (first.status, first.piece_id) == ("awarded", "r5c5")
    assert second == first
    assert len(list(db.scalars(select(PuzzleReward)))) == 1


def test_daily_cap_is_shared_between_practice_types() -> None:
    db, first_round = db_and_round("meaning-1")
    publish_month(db)
    assert issue_reward_for_completed_session(db, first_round.id, NOW, chooser=lambda pieces: pieces[0]).status == "awarded"
    progress = PracticeService(db)
    second = progress.get_or_create_session("default", "connection", "N2", ["connection-1"], now=NOW)
    progress.complete_question(second.id, "connection-1", NOW)
    progress.complete_session(second.id, NOW)
    assert issue_reward_for_completed_session(db, second.id, NOW, chooser=lambda pieces: pieces[1]).status == "already_claimed_today"


def test_unavailable_month_is_final_for_completed_round() -> None:
    db, practice = db_and_round()
    first = issue_reward_for_completed_session(db, practice.id, NOW)
    publish_month(db)
    assert first.status == "month_unavailable"
    assert issue_reward_for_completed_session(db, practice.id, NOW).status == "month_unavailable"
    assert not list(db.scalars(select(PuzzleReward)))


def test_incomplete_puzzle_is_unavailable() -> None:
    db, practice = db_and_round()
    publish_month(db, count=24)
    assert issue_reward_for_completed_session(db, practice.id, NOW).status == "month_unavailable"


def test_month_cap_stops_at_twenty_five() -> None:
    db, practice = db_and_round()
    version = publish_month(db)
    db.add(UserPuzzleProgress(user_id="default", year_month="2026-10", puzzle_version_id=version.id, acquired_count=25, completed_at=NOW))
    db.flush()
    assert issue_reward_for_completed_session(db, practice.id, NOW).status == "month_completed"


def test_reward_marks_learning_day_below_thirty_questions() -> None:
    db, practice = db_and_round()
    publish_month(db)
    result = issue_reward_for_completed_session(db, practice.id, NOW, chooser=lambda pieces: pieces[0])
    summary = db.scalar(select(LearningDaySummary))
    assert result.status == "awarded"
    assert summary is not None and summary.completed_questions == 1
    assert summary.qualified_by_reward is True
    assert summary.first_qualified_at.replace(tzinfo=timezone.utc) == NOW
