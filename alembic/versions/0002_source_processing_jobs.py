"""Extend source files and processing jobs for the upload pipeline."""

from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("source_files") as batch:
        batch.alter_column("document_type", new_column_name="media_type", existing_type=sa.String(32), nullable=False)

    with op.batch_alter_table("processing_jobs") as batch:
        batch.add_column(sa.Column("document_title", sa.String(512), nullable=False, server_default=""))
        batch.add_column(sa.Column("declared_level", sa.String(2), nullable=True))
        batch.add_column(sa.Column("pipeline_version", sa.String(32), nullable=False, server_default="1.0"))
        batch.add_column(sa.Column("task_key", sa.String(64), nullable=False, server_default="legacy"))
        batch.add_column(sa.Column("result_summary", sa.JSON(), nullable=False, server_default="{}"))
        batch.create_index("ix_processing_jobs_task_key", ["task_key"])


def downgrade() -> None:
    with op.batch_alter_table("processing_jobs") as batch:
        batch.drop_index("ix_processing_jobs_task_key")
        batch.drop_column("result_summary")
        batch.drop_column("task_key")
        batch.drop_column("pipeline_version")
        batch.drop_column("declared_level")
        batch.drop_column("document_title")

    with op.batch_alter_table("source_files") as batch:
        batch.alter_column("media_type", new_column_name="document_type", existing_type=sa.String(32), nullable=False)
