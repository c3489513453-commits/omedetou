"""Separate auxiliary practice by textbook and selected categories."""
from alembic import op
import sqlalchemy as sa
revision='0013'
down_revision='0012'
branch_labels=depends_on=None

def upgrade():
    with op.batch_alter_table('practice_sessions') as batch:
        batch.alter_column('level',existing_type=sa.String(2),type_=sa.String(16))
        batch.add_column(sa.Column('scope_key',sa.String(64),nullable=True))
        batch.add_column(sa.Column('book_title',sa.String(512),nullable=True))
        batch.add_column(sa.Column('selected_levels',sa.JSON(),nullable=True))
        batch.create_index('ix_practice_sessions_scope_key',['scope_key'])

def downgrade():
    # Scoped sessions cannot be represented by the old one-level contract.
    if op.get_bind().execute(sa.text('SELECT count(*) FROM practice_sessions WHERE scope_key IS NOT NULL')).scalar():
        raise RuntimeError('Cannot discard textbook-scoped practice sessions')
    with op.batch_alter_table('practice_sessions') as batch:
        batch.drop_index('ix_practice_sessions_scope_key')
        batch.drop_column('scope_key'); batch.drop_column('book_title'); batch.drop_column('selected_levels')
        batch.alter_column('level',existing_type=sa.String(16),type_=sa.String(2))
