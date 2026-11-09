"""Track received and client-reported textbook upload attempts."""
from alembic import op
import sqlalchemy as sa

revision = "0015_textbook_upload_attempts"
down_revision = "0014_textbook_registry"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("textbook_upload_attempts",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("owner_user_id", sa.String(64), sa.ForeignKey("learning_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("textbook_id", sa.String(64), sa.ForeignKey("textbooks.id", ondelete="SET NULL"), nullable=True),
        sa.Column("textbook_name", sa.String(512), nullable=False),
        sa.Column("files", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("stage", sa.String(32), nullable=False),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("upload_key", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_textbook_upload_attempts_owner_user_id", "textbook_upload_attempts", ["owner_user_id"])
    op.create_index("ix_textbook_upload_attempts_status", "textbook_upload_attempts", ["status"])


def downgrade():
    op.drop_table("textbook_upload_attempts")
