"""Create the local admin data model."""

from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


workflow_status = sa.Enum(
    "PENDING_REVIEW",
    "HAS_ISSUES",
    "EDITED_PENDING_CONFIRMATION",
    "PUBLISHED",
    "ARCHIVED",
    "PROCESSING_FAILED",
    name="workflowstatus",
)
job_status = sa.Enum(
    "QUEUED",
    "PARSING",
    "GENERATING",
    "VALIDATING",
    "WAITING_REVIEW",
    "COMPLETED",
    "FAILED",
    name="jobstatus",
)


def upgrade() -> None:
    op.create_table(
        "source_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("stored_path", sa.String(1024), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("document_type", sa.String(32), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("sha256"),
    )
    op.create_index("ix_source_files_sha256", "source_files", ["sha256"])
    op.create_index("ix_source_files_document_type", "source_files", ["document_type"])
    op.create_table(
        "cards",
        sa.Column("id", sa.String(17), primary_key=True),
        sa.Column("workflow_status", workflow_status, nullable=False),
        sa.Column("original_payload", sa.JSON(), nullable=False),
        sa.Column("draft_payload", sa.JSON(), nullable=False),
        sa.Column("published_payload", sa.JSON(), nullable=True),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_cards_workflow_status", "cards", ["workflow_status"])
    op.create_table(
        "card_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("card_id", sa.String(17), sa.ForeignKey("cards.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("card_id", "version_number"),
    )
    op.create_index("ix_card_versions_card_id", "card_versions", ["card_id"])
    op.create_table(
        "review_issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("card_id", sa.String(17), sa.ForeignKey("cards.id"), nullable=False),
        sa.Column("issue_type", sa.String(64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("blocking", sa.Boolean(), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_review_issues_card_id", "review_issues", ["card_id"])
    op.create_index("ix_review_issues_issue_type", "review_issues", ["issue_type"])
    op.create_table(
        "import_conflicts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("card_id", sa.String(17), sa.ForeignKey("cards.id"), nullable=False),
        sa.Column("incoming_payload", sa.JSON(), nullable=False),
        sa.Column("existing_version", sa.Integer(), nullable=False),
        sa.Column("resolution", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_import_conflicts_card_id", "import_conflicts", ["card_id"])
    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=False),
        sa.Column("status", job_status, nullable=False),
        sa.Column("document_type", sa.String(32), nullable=False),
        sa.Column("pdf_start", sa.Integer(), nullable=True),
        sa.Column("pdf_end", sa.Integer(), nullable=True),
        sa.Column("last_safe_stage", sa.String(32), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("artifact_paths", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_processing_jobs_source_file_id", "processing_jobs", ["source_file_id"])
    op.create_index("ix_processing_jobs_status", "processing_jobs", ["status"])


def downgrade() -> None:
    op.drop_table("processing_jobs")
    op.drop_table("import_conflicts")
    op.drop_table("review_issues")
    op.drop_table("card_versions")
    op.drop_table("cards")
    op.drop_table("source_files")
