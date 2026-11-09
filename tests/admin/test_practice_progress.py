from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from omedetou_admin.models import Base, LearningDaySummary, PracticeSession
from omedetou_admin.practice_service import PracticeService


def service() -> tuple[Session, PracticeService]:
    session = Session(create_engine("sqlite:///:memory:"))
    Base.metadata.create_all(session.bind)
    return session, PracticeService(session)


def at(hour: int, minute: int = 0, *, day: int = 8) -> datetime:
    return datetime(2026, 10, day, hour, minute, tzinfo=timezone.utc)

def test_textbook_and_multilevel_scopes_resume_independently():
    db, progress = service()
    all_a = progress.get_or_create_session('default','meaning',None,['a','b'],book_title='A',levels=[])
    n2_a = progress.get_or_create_session('default','meaning',None,['b'],book_title='A',levels=['N2'])
    multi = progress.get_or_create_session('default','meaning',None,['a','b'],book_title='A',levels=['N2','N1'])
    all_b = progress.get_or_create_session('default','meaning',None,['x'],book_title='B',levels=[])
    assert len({all_a.id,n2_a.id,multi.id,all_b.id})==4
    assert progress.get_or_create_session('default','meaning',None,['a','b'],book_title='A',levels=['N1','N2']).id==multi.id
    assert progress.get_or_create_session('default','meaning',None,['a','b'],book_title='A',levels=[]).id==all_a.id
    assert [i.status for i in all_a.items]==['pending','pending']


def test_sessions_are_separate_by_type_and_level_and_resume_across_days() -> None:
    db, progress = service()
    meaning = progress.get_or_create_session("default", "meaning", "N2", ["m1", "m2"], now=at(1))
    connection = progress.get_or_create_session("default", "connection", "N2", ["c1"], now=at(2))
    other_level = progress.get_or_create_session("default", "meaning", "N3", ["m3"], now=at(3))

    resumed = progress.get_or_create_session("default", "meaning", "N2", ["m1", "m2"], now=at(1, day=9))

    assert len({meaning.id, connection.id, other_level.id}) == 3
    assert resumed.id == meaning.id


def test_question_completion_is_idempotent_and_learning_day_aggregates_across_sessions() -> None:
    db, progress = service()
    meaning = progress.get_or_create_session("default", "meaning", "N1", [f"m{i}" for i in range(20)], now=at(1))
    connection = progress.get_or_create_session("default", "connection", "N5", [f"c{i}" for i in range(10)], now=at(1))
    for question_id in [f"m{i}" for i in range(20)]:
        progress.complete_question(meaning.id, question_id, at(2))
    progress.complete_question(meaning.id, "m0", at(3))
    for question_id in [f"c{i}" for i in range(10)]:
        progress.complete_question(connection.id, question_id, at(4))

    summary = db.scalar(select(LearningDaySummary))
    assert summary is not None
    assert summary.completed_questions == 30
    assert summary.qualified_by_count is True


def test_shanghai_date_is_used_around_midnight() -> None:
    db, progress = service()
    round_ = progress.get_or_create_session("default", "meaning", "N3", ["a", "b"], now=at(15, 59))
    progress.complete_question(round_.id, "a", at(15, 59))
    progress.complete_question(round_.id, "b", at(16, 1))

    summaries = list(db.scalars(select(LearningDaySummary).order_by(LearningDaySummary.local_date)))
    assert [(str(item.local_date), item.completed_questions) for item in summaries] == [("2026-10-08", 1), ("2026-10-09", 1)]


def test_removed_pending_questions_do_not_block_completion_and_next_round_is_new() -> None:
    db, progress = service()
    round_ = progress.get_or_create_session("default", "meaning", "N3", ["a", "b", "c"], now=at(1))
    progress.complete_question(round_.id, "a", at(2))
    resumed = progress.get_or_create_session("default", "meaning", "N3", ["a", "b"], now=at(3))
    progress.complete_question(resumed.id, "b", at(4))

    completed = progress.complete_session(resumed.id, at(5))
    next_round = progress.get_or_create_session("default", "meaning", "N3", ["a", "b"], now=at(6))

    assert completed.status == "completed"
    assert {item.question_id: item.status for item in completed.items}["c"] == "removed"
    assert next_round.id != completed.id
    assert next_round.status == "active"

