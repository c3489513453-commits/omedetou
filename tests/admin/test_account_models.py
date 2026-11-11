from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event, inspect, select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from omedetou_admin import models
from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database


@pytest.fixture(params=["metadata", "migration"])
def account_session(request, runtime_root):
    if request.param == "migration":
        engine = create_engine_for(Settings.from_env(project_root=runtime_root))
        migrate_database(engine)
    else:
        engine = create_engine("sqlite://")
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
        models.Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(models.LearningUser(id="user-a"))
        session.commit()
        yield session
    engine.dispose()


def require_account_models():
    required = ("UserSession", "AccountToken", "UserPreference", "UserWrongAnswer", "AuthRateLimit", "SecurityAuditEvent")
    assert all(hasattr(models, name) for name in required), "Canonical account models are missing"


def test_normalized_email_unique_but_legacy_credentials_nullable(account_session):
    require_account_models()
    legacy = account_session.get(models.LearningUser, "user-a")
    assert legacy.email is None and legacy.password_hash is None
    assert legacy.status == "pending_verification"
    account_session.add(models.LearningUser(id="user-b", normalized_email="taro@example.com"))
    account_session.commit()
    account_session.add(models.LearningUser(id="user-c", normalized_email="taro@example.com"))
    with pytest.raises(IntegrityError):
        account_session.commit()


def test_device_sessions_share_user_but_keep_unique_hashed_credentials(account_session):
    require_account_models()
    now = datetime.now(timezone.utc)
    account_session.add(models.UserSession(user_id="user-a", session_token_hash="session-hash", csrf_token_hash="csrf-hash", expires_at=now + timedelta(days=30)))
    account_session.commit()
    row = account_session.scalars(select(models.UserSession)).one()
    assert row.csrf_token_hash == "csrf-hash"
    assert row.created_at is not None and row.last_seen_at is not None and row.revoked_at is None
    columns = set(models.UserSession.__table__.columns.keys())
    assert not {"session_token", "csrf_token"} & columns
    account_session.add(models.UserSession(user_id="user-a", session_token_hash="other-hash", csrf_token_hash="other-csrf", expires_at=now))
    account_session.add(models.UserSession(user_id="user-a", session_token_hash="third-hash", csrf_token_hash="third-csrf", expires_at=now + timedelta(days=30)))
    account_session.commit()
    assert len(account_session.scalars(select(models.UserSession)).all()) == 3
    # Capacity is serialized by AuthService; credentials remain unique in SQL.
    account_session.add(models.UserSession(user_id="user-a", session_token_hash="session-hash", csrf_token_hash="new-csrf", expires_at=now))
    with pytest.raises(IntegrityError):
        account_session.commit()


def test_preferences_defaults(account_session):
    require_account_models()
    account_session.add(models.UserPreference(user_id="user-a"))
    account_session.commit()
    row = account_session.get(models.UserPreference, "user-a")
    assert (row.sound_enabled, row.volume, row.show_reading, row.autoplay_title_audio, row.autoplay_example_audio, row.theme) == (True, 70, True, False, False, "system")
    assert row.updated_at is not None


@pytest.mark.parametrize("values", [{"volume": -1}, {"volume": 101}, {"theme": "dark"}])
def test_preferences_reject_invalid_values(account_session, values):
    require_account_models()
    account_session.add(models.UserPreference(user_id="user-a", **values))
    with pytest.raises(IntegrityError):
        account_session.commit()


@pytest.mark.parametrize("values", [{"status": "unknown"}, {"avatar_key": "avatar_07"}, {"nickname": ""}])
def test_user_rejects_out_of_contract_state_and_profile(account_session, values):
    require_account_models()
    account_session.add(models.LearningUser(id="invalid", **values))
    with pytest.raises(IntegrityError):
        account_session.commit()


def test_rate_limit_window_is_persistent_and_unique(account_session):
    require_account_models()
    now = datetime(2026, 10, 9, tzinfo=timezone.utc)
    row = models.AuthRateLimit(key_hash="email-ip-hash", purpose="login", window_started_at=now, attempt_count=10)
    account_session.add(row)
    account_session.commit()
    account_session.expire_all()
    assert account_session.scalars(select(models.AuthRateLimit)).one().attempt_count == 10
    account_session.add(models.AuthRateLimit(key_hash="email-ip-hash", purpose="login", window_started_at=now, attempt_count=1))
    with pytest.raises(IntegrityError):
        account_session.commit()


def test_tokens_are_hash_only_with_user_purpose_lookup(account_session):
    require_account_models()
    account_session.add(models.AccountToken(user_id="user-a", purpose="verify_email", token_hash="token-hash", expires_at=datetime.now(timezone.utc) + timedelta(hours=24)))
    account_session.commit()
    row = account_session.scalars(select(models.AccountToken)).one()
    assert row.used_at is None and row.target_email is None and row.created_at is not None
    indexes = inspect(account_session.bind).get_indexes("account_tokens")
    assert any(index["column_names"] == ["user_id", "purpose"] for index in indexes)
    assert "token" not in models.AccountToken.__table__.columns


@pytest.mark.parametrize("values", [
    {"practice_type": "meaning", "card_id": "card-1", "usage_index": 0},
    {"practice_type": "connection", "exercise_id": "exercise-1"},
])
def test_wrong_answer_business_identity_is_unique_per_user(account_session, values):
    require_account_models()
    account_session.add(models.UserWrongAnswer(user_id="user-a", **values))
    account_session.commit()
    row = account_session.scalars(select(models.UserWrongAnswer)).one()
    assert row.wrong_count == 1 and row.first_attempt_correct is False and row.resolved_at is None
    account_session.add(models.UserWrongAnswer(user_id="user-a", **values))
    with pytest.raises(IntegrityError):
        account_session.commit()


def test_user_delete_cascades_account_rows_and_anonymizes_audit_owner(account_session):
    require_account_models()
    now = datetime.now(timezone.utc)
    account_session.add_all([
        models.UserSession(user_id="user-a", session_token_hash="hash", csrf_token_hash="csrf", expires_at=now),
        models.AccountToken(user_id="user-a", purpose="reset_password", token_hash="token", expires_at=now),
        models.UserPreference(user_id="user-a"),
        models.UserWrongAnswer(user_id="user-a", practice_type="connection", exercise_id="exercise-1"),
        models.SecurityAuditEvent(user_id="user-a", event="deletion_finalized", result="success"),
    ])
    account_session.commit()
    account_session.execute(delete(models.LearningUser).where(models.LearningUser.id == "user-a"))
    account_session.commit()
    for model in (models.UserSession, models.AccountToken, models.UserPreference, models.UserWrongAnswer):
        assert account_session.scalars(select(model)).all() == []
    audit = account_session.scalars(select(models.SecurityAuditEvent)).one()
    assert audit.user_id is None and audit.event == "deletion_finalized"
