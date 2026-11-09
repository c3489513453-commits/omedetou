"""Persist the first wrong attempt independently of question completion."""
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("practice_session_items", sa.Column("first_wrong_at", sa.DateTime(timezone=True), nullable=True))


def downgrade():
    with op.batch_alter_table("practice_session_items") as batch:
        batch.drop_column("first_wrong_at")
