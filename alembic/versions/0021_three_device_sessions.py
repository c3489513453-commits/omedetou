"""Allow three concurrent device sessions without rewriting existing logins."""
from alembic import op
import sqlalchemy as sa

revision = '0021_three_device_sessions'
down_revision = '0020_grammar_favorites'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_index('ix_user_sessions_user_id', table_name='user_sessions')
    op.create_index('ix_user_sessions_user_id', 'user_sessions', ['user_id'], unique=False)


def downgrade():
    # Never silently revoke devices to satisfy an older schema.
    multiple = op.get_bind().execute(sa.text(
        'SELECT user_id FROM user_sessions GROUP BY user_id HAVING COUNT(*) > 1 LIMIT 1'
    )).first()
    if multiple:
        raise RuntimeError('Cannot restore single-device schema while multiple sessions exist')
    op.drop_index('ix_user_sessions_user_id', table_name='user_sessions')
    op.create_index('ix_user_sessions_user_id', 'user_sessions', ['user_id'], unique=True)
