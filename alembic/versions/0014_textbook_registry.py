"""Persistent textbook catalogue, owner isolation and study preferences."""
from alembic import op
import sqlalchemy as sa

revision = "0014_textbook_registry"
down_revision = "0013"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("textbooks",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("scope_title", sa.String(512), nullable=False, unique=True),
        sa.Column("owner_user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("color", sa.String(7), nullable=False),
        sa.Column("levels", sa.JSON(), nullable=False),
        sa.Column("upload_key", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("owner_user_id", "upload_key", name="uq_textbook_upload_key"))
    op.create_index("ix_textbooks_owner_user_id", "textbooks", ["owner_user_id"])
    op.create_table("user_textbook_selections",
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("textbook_id", sa.String(64), sa.ForeignKey("textbooks.id", ondelete="CASCADE"), nullable=False))
    op.create_table("user_textbook_plans",
        sa.Column("user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("textbook_id", sa.String(64), sa.ForeignKey("textbooks.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("daily_goal", sa.Integer(), nullable=False))
    with op.batch_alter_table("processing_jobs") as batch:
        batch.add_column(sa.Column("textbook_id", sa.String(64), nullable=True))
        batch.add_column(sa.Column("coverage_levels", sa.JSON(), nullable=True))
        batch.create_foreign_key("fk_processing_jobs_textbook", "textbooks", ["textbook_id"], ["id"], ondelete="SET NULL")
        batch.create_index("ix_processing_jobs_textbook_id", ["textbook_id"])

def downgrade():
    with op.batch_alter_table("processing_jobs") as batch:
        batch.drop_index("ix_processing_jobs_textbook_id")
        batch.drop_constraint("fk_processing_jobs_textbook", type_="foreignkey")
        batch.drop_column("coverage_levels")
        batch.drop_column("textbook_id")
    op.drop_table("user_textbook_plans")
    op.drop_table("user_textbook_selections")
    op.drop_table("textbooks")
