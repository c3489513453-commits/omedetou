"""Add the independent connection exercise domain."""

from alembic import op
import sqlalchemy as sa


revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def timestamps():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "connection_candidates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_usage_key", sa.String(32), nullable=False),
        sa.Column("card_id", sa.String(17), sa.ForeignKey("cards.id"), nullable=False),
        sa.Column("usage_index", sa.Integer(), nullable=False),
        sa.Column("card_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("source_fingerprints", sa.JSON(), nullable=False),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=True),
        sa.Column("import_batch_id", sa.Integer(), sa.ForeignKey("import_batches.id"), nullable=True),
        sa.Column("skip_reason", sa.Text(), nullable=True),
        *timestamps(),
        sa.UniqueConstraint("source_usage_key"),
    )
    for name in ("source_usage_key", "card_id", "status", "import_batch_id"):
        op.create_index(f"ix_connection_candidates_{name}", "connection_candidates", [name])

    op.create_table(
        "connection_generation_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("candidate_id", sa.Integer(), sa.ForeignKey("connection_candidates.id"), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False, unique=True),
        sa.Column("input_fingerprint", sa.String(80), nullable=False),
        sa.Column("workflow_version", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("last_safe_stage", sa.String(32), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("request_summary", sa.JSON(), nullable=False),
        *timestamps(),
    )
    for name in ("candidate_id", "idempotency_key", "status"):
        op.create_index(f"ix_connection_generation_jobs_{name}", "connection_generation_jobs", [name])

    op.create_table(
        "connection_raw_candidates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("connection_generation_jobs.id"), nullable=False),
        sa.Column("raw_output", sa.Text(), nullable=False),
        sa.Column("parsed_payload", sa.JSON(), nullable=True),
        sa.Column("schema_version", sa.String(16), nullable=False),
        sa.Column("workflow_version", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_connection_raw_candidates_job_id", "connection_raw_candidates", ["job_id"])

    op.create_table(
        "connection_exercises",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("source_usage_key", sa.String(32), sa.ForeignKey("connection_candidates.source_usage_key"), nullable=False, unique=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("current_version_number", sa.Integer(), nullable=True),
        sa.Column("current_publication_id", sa.Integer(), nullable=True),
        sa.Column("stale_reason", sa.Text(), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
    )
    op.create_index("ix_connection_exercises_source_usage_key", "connection_exercises", ["source_usage_key"])
    op.create_index("ix_connection_exercises_status", "connection_exercises", ["status"])

    op.create_table(
        "connection_exercise_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exercise_id", sa.String(32), sa.ForeignKey("connection_exercises.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("morphology_summary", sa.JSON(), nullable=False),
        sa.Column("validation_summary", sa.JSON(), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("exercise_id", "version_number"),
    )
    op.create_index("ix_connection_exercise_versions_exercise_id", "connection_exercise_versions", ["exercise_id"])

    op.create_table(
        "connection_publications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exercise_id", sa.String(32), sa.ForeignKey("connection_exercises.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("source_fingerprints", sa.JSON(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("exercise_id", "version_number"),
    )
    op.create_index("ix_connection_publications_exercise_id", "connection_publications", ["exercise_id"])

    op.create_table(
        "connection_review_issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exercise_id", sa.String(32), sa.ForeignKey("connection_exercises.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=True),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("blocking", sa.Boolean(), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_connection_review_issues_exercise_id", "connection_review_issues", ["exercise_id"])
    op.create_index("ix_connection_review_issues_code", "connection_review_issues", ["code"])


def downgrade() -> None:
    for table in (
        "connection_review_issues",
        "connection_publications",
        "connection_exercise_versions",
        "connection_exercises",
        "connection_raw_candidates",
        "connection_generation_jobs",
        "connection_candidates",
    ):
        op.drop_table(table)
