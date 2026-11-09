"""Add versioned audio assets and generation jobs."""

from alembic import op
import sqlalchemy as sa


revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "audio_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("card_id", sa.String(17), sa.ForeignKey("cards.id"), nullable=False),
        sa.Column("usage_index", sa.Integer(), nullable=True),
        sa.Column("slot_key", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("source_text", sa.Text(), nullable=False),
        sa.Column("adapted_text", sa.Text(), nullable=False),
        sa.Column("synthesis_text_override", sa.Text(), nullable=True),
        sa.Column("input_fingerprint", sa.String(64), nullable=False),
        sa.Column("engine", sa.String(64), nullable=False),
        sa.Column("engine_version", sa.String(32), nullable=False),
        sa.Column("model_uuid", sa.String(36), nullable=False),
        sa.Column("voice_name", sa.String(128), nullable=False),
        sa.Column("style_id", sa.Integer(), nullable=False),
        sa.Column("preset_version", sa.String(32), nullable=False),
        sa.Column("speed", sa.Float(), nullable=False),
        sa.Column("pitch", sa.Float(), nullable=False),
        sa.Column("status", sa.Enum("PENDING", "QUEUED", "GENERATING", "GENERATED", "APPROVED", "PUBLISHED", "FAILED", "STALE", "ARCHIVED", name="audioassetstatus"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("wav_relative_path", sa.String(1024), nullable=True),
        sa.Column("mp3_relative_path", sa.String(1024), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("size_bytes", sa.Integer(), nullable=True),
        sa.Column("sha256", sa.String(64), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("card_id", "slot_key", "input_fingerprint", name="uq_audio_asset_version"),
    )
    op.create_index("ix_audio_assets_card_id", "audio_assets", ["card_id"])
    op.create_index("ix_audio_assets_input_fingerprint", "audio_assets", ["input_fingerprint"])
    op.create_index("ix_audio_assets_status", "audio_assets", ["status"])
    op.create_index(
        "uq_audio_asset_published_slot", "audio_assets", ["card_id", "slot_key"],
        unique=True, sqlite_where=sa.text("status = 'PUBLISHED'"),
    )
    op.create_table(
        "audio_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("scope", sa.String(16), nullable=False),
        sa.Column("import_batch_id", sa.Integer(), sa.ForeignKey("import_batches.id"), nullable=True),
        sa.Column("status", sa.Enum("QUEUED", "RUNNING", "COMPLETED", "PARTIAL", "FAILED", "CANCELLED", name="audiojobstatus"), nullable=False),
        sa.Column("requested_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_audio_jobs_import_batch_id", "audio_jobs", ["import_batch_id"])
    op.create_index("ix_audio_jobs_status", "audio_jobs", ["status"])
    op.create_table(
        "audio_job_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("audio_jobs.id"), nullable=False),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("audio_assets.id"), nullable=False),
        sa.Column("status", sa.Enum("QUEUED", "GENERATING", "COMPLETED", "FAILED", "CANCELLED", name="audiojobitemstatus"), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("job_id", "asset_id", name="uq_audio_job_asset"),
    )
    op.create_index("ix_audio_job_items_job_id", "audio_job_items", ["job_id"])
    op.create_index("ix_audio_job_items_asset_id", "audio_job_items", ["asset_id"])
    op.create_index("ix_audio_job_items_status", "audio_job_items", ["status"])


def downgrade() -> None:
    op.drop_table("audio_job_items")
    op.drop_table("audio_jobs")
    op.drop_table("audio_assets")
