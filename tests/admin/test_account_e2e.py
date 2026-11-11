"""Cross-module HTTP lifecycle; only the published puzzle is fixture data.

Breaks caught: owner scope lost at an API boundary, reward/practice FK deletion,
stale sessions accepted, or preferences/deletion/admin state not restored.
"""
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
from sqlalchemy import select

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import (
    LearningDaySummary, PracticeSession, Puzzle, PuzzlePiece, PuzzleReward,
    PuzzleVersion, SecurityAuditEvent, UserWrongAnswer,
)


PASSWORD = "lifecycle test password"
PREFERENCES = {"sound_enabled": False, "volume": 23, "show_reading": False,
               "autoplay_title_audio": True, "autoplay_example_audio": False, "theme": "light"}


def publish_puzzle(app):
    now = datetime.now(timezone.utc)
    month = (now + timedelta(hours=8)).strftime("%Y-%m")
    with app.state.session_factory.begin() as db:
        puzzle = Puzzle(name="Lifecycle fixture", year_month=month)
        version = PuzzleVersion(version_number=1, status="published", source_path="fixture",
                                master_path="fixture/master.webp", thumbnail_path="fixture/thumb.webp",
                                published_at=now - timedelta(days=2))
        puzzle.versions.append(version)
        for index in range(25):
            version.pieces.append(PuzzlePiece(piece_id=f"r{index // 5 + 1}c{index % 5 + 1}",
                                             row=index // 5, column=index % 5,
                                             image_path=f"fixture/{index}.webp", edges={}))
        db.add(puzzle)
        for path in [version.master_path, version.thumbnail_path, *[piece.image_path for piece in version.pieces]]:
            asset = app.state.puzzle_storage.resolve(path)
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_bytes(b"fixture asset")
    return month, now


def register_verify_login(client, email):
    assert client.post("/api/auth/register", json={"email": email, "password": PASSWORD,
                       "nickname": email.split("@")[0]}).status_code == 202
    messages = client.get("/api/dev-mail").json()["items"]
    message = next(item for item in messages if item["to"] == email)
    text = client.get("/api/dev-mail/" + message["id"]).json()["text"]
    token = parse_qs(urlsplit(text.split("確認リンク: ")[-1]).fragment.split("?", 1)[1])["token"][0]
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    return login(client, email)


def login(client, email):
    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    client.headers["X-CSRF-Token"] = client.cookies["omedetou_csrf"]
    return response.json()["user"]["id"]


def practice(client, ids, completed_at, *, finish=True):
    response = client.post("/api/learning/practice/sessions", json={
        "practice_type": "meaning", "level": "N3", "question_ids": ids})
    assert response.status_code == 200, response.text
    path = "/api/learning/practice/sessions/" + response.json()["id"]
    for question in ids:
        response = client.post(path + f"/questions/{question}/complete", json={
            "is_correct": False, "completed_at": completed_at.isoformat()})
        assert response.status_code == 200, response.text
    if finish:
        response = client.post(path + "/complete", json={"completed_at": completed_at.isoformat()})
        assert response.status_code == 200, response.text
        assert response.json()["reward"]["status"] == "awarded"
    return path.rsplit("/", 1)[1]


def test_account_lifecycle_preserves_rewards_and_other_users(runtime_root):
    app = create_app(Settings.from_env(runtime_root))
    month, now = publish_puzzle(app)
    with TestClient(app) as first, TestClient(app) as other, TestClient(app) as replacement:
        first_id = register_verify_login(first, "first@example.com")
        other_id = register_verify_login(other, "other@example.com")
        round_a = practice(first, ["card-a::0"], now)
        round_b = practice(other, ["card-a::0"], now)
        practice(first, [f"ordinary-{index}::0" for index in range(30)], now - timedelta(days=1), finish=False)
        assert first.get("/api/me/summary").json() == {"cumulative_learning_days": 2, "puzzle_reward_count": 1, "memorized_grammar_count": 0}
        for client, foreign in [(first, round_b), (other, round_a)]:
            assert client.get(f"/api/learning/practice/sessions/{foreign}").status_code == 404
            assert client.post(f"/api/learning/practice/sessions/{foreign}/questions/card-a::0/complete",
                               json={"is_correct": True}).status_code == 404
        with app.state.session_factory() as db:
            wrong = db.scalars(select(UserWrongAnswer).where(UserWrongAnswer.card_id == "card-a")).all()
            assert {(row.user_id, row.usage_index, row.wrong_count) for row in wrong} == {(first_id, 0, 1), (other_id, 0, 1)}
        assert first.put("/api/me/preferences", json=PREFERENCES).status_code == 200
        assert first.patch("/api/me/profile", json={"nickname": "保存昵称", "avatar_key": "avatar_06"}).status_code == 200
        assert login(replacement, "first@example.com") == first_id
        assert first.get("/api/me").status_code == 200
        assert replacement.get("/api/me").status_code == 200
        # Three devices coexist. Only the fourth replaces the oldest login.
        with TestClient(app) as third, TestClient(app) as fourth:
            assert login(third, "first@example.com") == first_id
            assert login(fourth, "first@example.com") == first_id
        assert first.get("/api/me").json()["code"] == "session_replaced"
        assert first.post("/api/me/clear-learning-data", json={"password": PASSWORD, "confirm": True}).status_code == 401
        restored = replacement.get("/api/me/preferences").json()["preferences"]
        assert {key: restored[key] for key in PREFERENCES} == PREFERENCES
        result = replacement.post("/api/me/clear-learning-data", json={"password": PASSWORD, "confirm": True})
        assert result.status_code == 200, result.text
        assert result.json()["deleted"] == {"practice_sessions": 2, "wrong_answers": 31, "ordinary_learning_days": 1}
        assert result.json()["preserved"] == {"account": True, "preferences": True, "puzzle_rewards": 1, "reward_qualified_days": 1}
        assert replacement.get("/api/me").json()["user"]["nickname"] == "保存昵称"
        assert replacement.get("/api/me/preferences").json()["preferences"] == restored
        assert replacement.get("/api/me/summary").json() == {"cumulative_learning_days": 1, "puzzle_reward_count": 1, "memorized_grammar_count": 0}
        assert replacement.get(f"/api/learning/puzzles/{month}?user_id={other_id}").json()["acquired_count"] == 1
        with app.state.session_factory() as db:
            reward = db.scalar(select(PuzzleReward).where(PuzzleReward.user_id == first_id))
            assert reward.practice_session_id is None
            day = db.scalar(select(LearningDaySummary).where(LearningDaySummary.user_id == first_id))
            assert day.completed_questions == 0 and day.qualified_by_reward and not day.qualified_by_count
            assert db.get(PracticeSession, round_b).user_id == other_id
            assert db.scalar(select(UserWrongAnswer).where(UserWrongAnswer.user_id == other_id)).wrong_count == 1
        assert replacement.post("/api/me/request-deletion", json={"password": PASSWORD, "confirm": True}).status_code == 202
        assert replacement.get("/api/me").json()["user"]["status"] == "pending_deletion"
        assert replacement.get("/api/learning/cards").json()["code"] == "account_pending_deletion"
        login(replacement, "first@example.com")
        assert replacement.post("/api/me/cancel-deletion", json={"confirm": True}).status_code == 200
        assert replacement.get("/api/learning/cards").status_code == 200
        assert other.post(f"/api/users/{first_id}/disable", json={}).status_code == 200
        assert replacement.get("/api/me").status_code == 401
        assert replacement.post("/api/auth/login", json={"email": "first@example.com", "password": PASSWORD}).json()["code"] == "account_disabled"
        assert other.post(f"/api/users/{first_id}/restore", json={}).status_code == 200
        assert replacement.get("/api/me").status_code == 401
        login(replacement, "first@example.com")
        assert replacement.get("/api/me/summary").json() == {"cumulative_learning_days": 1, "puzzle_reward_count": 1, "memorized_grammar_count": 0}
        assert other.get("/api/me/summary").json() == {"cumulative_learning_days": 1, "puzzle_reward_count": 1, "memorized_grammar_count": 0}
        with app.state.session_factory() as db:
            events = set(db.scalars(select(SecurityAuditEvent.event).where(SecurityAuditEvent.user_id == first_id)))
            assert {"login_session_replaced", "learning_data_cleared", "account_deletion_requested", "account_deletion_cancelled", "admin_user_disabled", "admin_user_restored"} <= events
