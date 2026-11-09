"""Track source import batches for safe management."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_batches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=True),
        sa.Column("processing_job_id", sa.Integer(), sa.ForeignKey("processing_jobs.id"), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    for name in ("kind", "source_file_id", "processing_job_id", "deleted_at"):
        op.create_index(f"ix_import_batches_{name}", "import_batches", [name])
    with op.batch_alter_table("cards") as batch:
        batch.add_column(sa.Column("import_batch_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_cards_import_batch", "import_batches", ["import_batch_id"], ["id"])
        batch.create_index("ix_cards_import_batch_id", ["import_batch_id"])
    # Existing cards predate reliable batch tracking. Keep them manageable in
    # one explicitly labelled historical batch instead of guessing provenance.
    op.execute(sa.text("""
        INSERT INTO import_batches (filename, kind, source_file_id, processing_job_id, deleted_at, created_at)
        SELECT '历史导入卡片', 'historical', NULL, NULL, NULL, CURRENT_TIMESTAMP
        WHERE EXISTS (SELECT 1 FROM cards WHERE import_batch_id IS NULL)
    """))
    op.execute(sa.text("""
        UPDATE cards SET import_batch_id = (
            SELECT id FROM import_batches WHERE kind = 'historical' ORDER BY id DESC LIMIT 1
        ) WHERE import_batch_id IS NULL
    """))


def downgrade() -> None:
    with op.batch_alter_table("cards") as batch:
        batch.drop_index("ix_cards_import_batch_id")
        batch.drop_constraint("fk_cards_import_batch", type_="foreignkey")
        batch.drop_column("import_batch_id")
    op.drop_table("import_batches")
