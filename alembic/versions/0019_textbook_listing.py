"""Public textbook shelf control, preserving existing catalogue availability."""
from alembic import op
import sqlalchemy as sa
revision='0019_textbook_listing'
down_revision='0018_grammar_releases'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('textbooks',sa.Column('listed',sa.Boolean(),nullable=False,server_default=sa.true()))

def downgrade():
    op.drop_column('textbooks','listed')
