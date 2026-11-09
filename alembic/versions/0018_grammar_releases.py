"""Separate verified production sources from complete learner releases."""
from alembic import op
import sqlalchemy as sa

revision = '0018_grammar_releases'
down_revision = '0017_textbook_materials'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('grammar_releases',
        sa.Column('card_id', sa.String(17), sa.ForeignKey('cards.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('live_snapshot', sa.JSON(), nullable=True),
        sa.Column('prepared_version', sa.Integer(), nullable=True),
        sa.Column('auto_release', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('suspended', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('revision', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()))


def downgrade():
    op.drop_table('grammar_releases')
