"""Opt in individual imports to the complete content production workflow."""
from alembic import op
import sqlalchemy as sa
revision = '0016_processing_auto_complete'
down_revision = '0015_textbook_upload_attempts'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('processing_jobs',sa.Column('auto_complete',sa.Boolean(),nullable=False,server_default=sa.false()))


def downgrade():
    op.drop_column('processing_jobs','auto_complete')
