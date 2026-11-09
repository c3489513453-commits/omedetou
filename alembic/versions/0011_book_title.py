"""Store the textbook name chosen for a processing job."""

from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("processing_jobs") as batch:
        batch.add_column(sa.Column("book_title", sa.String(512), nullable=True))


def downgrade():
    with op.batch_alter_table("processing_jobs") as batch:
        batch.drop_column("book_title")
