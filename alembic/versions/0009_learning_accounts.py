"""Extend the canonical learning identity with account-owned records."""

from alembic import op
import sqlalchemy as sa


revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

REWARD_FK = "fk_puzzle_rewards_practice_session_id_practice_sessions"
FK_NAMES = {"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"}


def upgrade() -> None:
    # Keep every pre-registration owner and its data links; never seed credentials.
    with op.batch_alter_table("learning_users") as batch:
        for name, kind in (
            ("email", sa.String(254)), ("normalized_email", sa.String(254)),
            ("password_hash", sa.Text()), ("nickname", sa.String(30)),
            ("avatar_key", sa.String(16)), ("email_verified_at", sa.DateTime(timezone=True)),
            ("deletion_requested_at", sa.DateTime(timezone=True)),
        ):
            batch.add_column(sa.Column(name, kind, nullable=True))
        batch.add_column(sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
        batch.alter_column("status", existing_type=sa.String(16), type_=sa.String(32), server_default="pending_verification")
        batch.create_check_constraint("ck_learning_user_status", "status IN ('pending_verification', 'active', 'disabled', 'pending_deletion')")
        batch.create_check_constraint("ck_learning_user_avatar", "avatar_key IS NULL OR avatar_key IN ('avatar_01', 'avatar_02', 'avatar_03', 'avatar_04', 'avatar_05', 'avatar_06')")
        batch.create_check_constraint("ck_learning_user_nickname", "nickname IS NULL OR length(trim(nickname)) BETWEEN 1 AND 30")
        batch.create_index("ix_learning_users_normalized_email", ["normalized_email"], unique=True)
        batch.create_index("ix_learning_users_status", ["status"])
    op.execute(sa.text("UPDATE learning_users SET updated_at=created_at"))
    op.execute(sa.text("UPDATE learning_users SET status='pending_verification' WHERE status='active'"))
    with op.batch_alter_table("learning_users") as batch:
        batch.alter_column("updated_at", existing_type=sa.DateTime(timezone=True), nullable=False)

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_token_hash", sa.String(64), nullable=False),
        sa.Column("csrf_token_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"], unique=True)
    op.create_index("ix_user_sessions_session_token_hash", "user_sessions", ["session_token_hash"], unique=True)
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])

    op.create_table(
        "account_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("target_email", sa.String(254), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("purpose IN ('verify_email', 'reset_password', 'change_email')", name="ck_account_token_purpose"),
    )
    op.create_index("ix_account_tokens_token_hash", "account_tokens", ["token_hash"], unique=True)
    op.create_index("ix_account_tokens_user_purpose", "account_tokens", ["user_id", "purpose"])
    op.create_index("ix_account_tokens_expires_at", "account_tokens", ["expires_at"])

    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("sound_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("volume", sa.Integer(), nullable=False, server_default="70"),
        sa.Column("show_reading", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("autoplay_title_audio", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("autoplay_example_audio", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("theme", sa.String(16), nullable=False, server_default="system"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("volume BETWEEN 0 AND 100", name="ck_user_preference_volume"),
        sa.CheckConstraint("theme IN ('system', 'light')", name="ck_user_preference_theme"),
    )

    op.create_table(
        "user_wrong_answers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("practice_type", sa.String(16), nullable=False),
        sa.Column("card_id", sa.String(17), nullable=True),
        sa.Column("usage_index", sa.Integer(), nullable=True),
        sa.Column("exercise_id", sa.String(64), nullable=True),
        sa.Column("first_attempt_correct", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("wrong_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "card_id", "usage_index", name="uq_wrong_answer_meaning"),
        sa.UniqueConstraint("user_id", "exercise_id", name="uq_wrong_answer_connection"),
        sa.CheckConstraint("(practice_type = 'meaning' AND card_id IS NOT NULL AND usage_index IS NOT NULL AND usage_index >= 0 AND exercise_id IS NULL) OR (practice_type = 'connection' AND exercise_id IS NOT NULL AND card_id IS NULL AND usage_index IS NULL)", name="ck_wrong_answer_identity"),
        sa.CheckConstraint("wrong_count >= 1", name="ck_wrong_answer_count"),
    )
    op.create_index("ix_user_wrong_answers_user_id", "user_wrong_answers", ["user_id"])

    op.create_table(
        "auth_rate_limits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key_hash", sa.String(64), nullable=False),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("key_hash", "purpose", "window_started_at", name="uq_auth_rate_limit_window"),
        sa.CheckConstraint("attempt_count >= 0", name="ck_auth_rate_limit_count"),
    )
    op.create_index("ix_auth_rate_limits_window_started_at", "auth_rate_limits", ["window_started_at"])

    op.create_table(
        "security_audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("event", sa.String(64), nullable=False),
        sa.Column("result", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_security_audit_events_user_id", "security_audit_events", ["user_id"])
    op.create_index("ix_security_audit_events_created_at", "security_audit_events", ["created_at"])

    with op.batch_alter_table("puzzle_rewards", naming_convention=FK_NAMES) as batch:
        batch.drop_constraint(REWARD_FK, type_="foreignkey")
        batch.alter_column("practice_session_id", existing_type=sa.String(64), nullable=True)
        batch.create_foreign_key(REWARD_FK, "practice_sessions", ["practice_session_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    if op.get_bind().execute(sa.text("SELECT 1 FROM puzzle_rewards WHERE practice_session_id IS NULL LIMIT 1")).first() is not None:
        raise RuntimeError("Cannot downgrade with detached puzzle rewards; restore their original practice links first")
    with op.batch_alter_table("puzzle_rewards", naming_convention=FK_NAMES) as batch:
        batch.drop_constraint(REWARD_FK, type_="foreignkey")
        batch.alter_column("practice_session_id", existing_type=sa.String(64), nullable=False)
        batch.create_foreign_key(REWARD_FK, "practice_sessions", ["practice_session_id"], ["id"])
    for table in ("security_audit_events", "auth_rate_limits", "user_wrong_answers", "user_preferences", "account_tokens", "user_sessions"):
        op.drop_table(table)
    op.execute(sa.text("UPDATE learning_users SET status='active' WHERE status IN ('pending_verification', 'pending_deletion')"))
    with op.batch_alter_table("learning_users") as batch:
        for name in ("ck_learning_user_status", "ck_learning_user_avatar", "ck_learning_user_nickname"):
            batch.drop_constraint(name, type_="check")
        batch.drop_index("ix_learning_users_normalized_email")
        batch.drop_index("ix_learning_users_status")
        for name in ("email", "normalized_email", "password_hash", "nickname", "avatar_key", "email_verified_at", "deletion_requested_at", "updated_at"):
            batch.drop_column(name)
        batch.alter_column("status", existing_type=sa.String(32), type_=sa.String(16), server_default="active")
