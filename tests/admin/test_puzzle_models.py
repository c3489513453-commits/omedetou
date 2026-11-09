from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from omedetou_admin.models import LearningUser, PracticeSession, Puzzle, PuzzlePiece, PuzzleReward, PuzzleVersion


def published_puzzle():
    puzzle = Puzzle(name="十月风车", year_month="2026-10")
    version = PuzzleVersion(
        version_number=1,
        status="published",
        source_path="source.png",
        master_path="master.webp",
        thumbnail_path="thumb.webp",
        manifest_path="manifest.json",
        crop={"x": 0, "y": 0, "size": 100},
    )
    puzzle.versions.append(version)
    return puzzle, version


def test_daily_rewards_and_monthly_pieces_are_unique(db_session):
    user = LearningUser(id="default")
    puzzle, version = published_puzzle()
    version.pieces.extend([
        PuzzlePiece(piece_id="piece-00", row=0, column=0, image_path="pieces/00.webp", edges={}),
        PuzzlePiece(piece_id="piece-01", row=0, column=1, image_path="pieces/01.webp", edges={}),
    ])
    db_session.add_all([user, puzzle])
    db_session.flush()
    db_session.add_all([
        PracticeSession(id=session_id, user_id=user.id, practice_type="meaning", level="N5", content_fingerprint="fixture")
        for session_id in ("session-a", "session-b")
    ])
    db_session.flush()
    db_session.add_all([
        PuzzleReward(user_id=user.id, local_date=date(2026, 10, 8), year_month="2026-10", puzzle_version_id=version.id, piece_id="piece-00", practice_session_id="session-a"),
        PuzzleReward(user_id=user.id, local_date=date(2026, 10, 8), year_month="2026-10", puzzle_version_id=version.id, piece_id="piece-01", practice_session_id="session-b"),
    ])
    with pytest.raises(IntegrityError):
        db_session.commit()

