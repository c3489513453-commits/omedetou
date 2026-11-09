"""Persist textbook comprehensive rounds independently of auxiliary practice."""
from alembic import op
import sqlalchemy as sa
revision = "0012"
down_revision = "0011"
branch_labels = depends_on = None

def upgrade():
    op.create_table("comprehensive_rounds", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("learning_users.id"), nullable=False),
        sa.Column("book_title", sa.String(512), nullable=False), sa.Column("state", sa.JSON(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False), sa.UniqueConstraint("user_id", "book_title"))
    op.create_index("ix_comprehensive_rounds_user_id", "comprehensive_rounds", ["user_id"])

def downgrade():
    op.drop_table("comprehensive_rounds")
