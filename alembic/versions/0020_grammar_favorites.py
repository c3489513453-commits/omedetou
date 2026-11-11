"""Account-owned grammar bookmarks; existing learning records unchanged."""
from alembic import op
import sqlalchemy as sa

revision = '0020_grammar_favorites'
down_revision = '0019_textbook_listing'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('grammar_favorites',
        sa.Column('user_id', sa.String(64), sa.ForeignKey('learning_users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('card_id', sa.String(17), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))


def downgrade():
    op.drop_table('grammar_favorites')
