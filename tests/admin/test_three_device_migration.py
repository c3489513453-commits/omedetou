from alembic import command
import pytest
from sqlalchemy import inspect, text

from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database
from test_account_migration import run_revision


def test_device_limit_migration_preserves_existing_session_and_safe_downgrade(runtime_root):
    engine = create_engine_for(Settings.from_env(runtime_root))
    try:
        run_revision(engine, command.upgrade, '0020_grammar_favorites')
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO learning_users (id,status,created_at,updated_at) VALUES ('old-user','active','2026-11-01','2026-11-01')"))
            conn.execute(text("INSERT INTO user_sessions VALUES (11,'old-user',:digest,:csrf,'2026-11-01','2026-12-01','2026-11-02',NULL)"), {'digest':'a'*64,'csrf':'b'*64})
            before = conn.execute(text('SELECT * FROM user_sessions')).one()
        migrate_database(engine)
        migrate_database(engine)
        index = next(item for item in inspect(engine).get_indexes('user_sessions') if item['name']=='ix_user_sessions_user_id')
        assert not index['unique']
        with engine.begin() as conn:
            assert conn.execute(text('SELECT * FROM user_sessions')).one() == before
            conn.execute(text("INSERT INTO user_sessions SELECT 12,user_id,:digest,csrf_token_hash,created_at,expires_at,last_seen_at,revoked_at FROM user_sessions WHERE id=11"), {'digest':'c'*64})
        with pytest.raises(RuntimeError, match='multiple sessions'):
            run_revision(engine, command.downgrade, '0020_grammar_favorites')
        with engine.begin() as conn:
            assert conn.execute(text('SELECT COUNT(*) FROM user_sessions')).scalar_one() == 2
            assert conn.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == '0021_three_device_sessions'
            conn.execute(text('DELETE FROM user_sessions WHERE id=12'))
        run_revision(engine, command.downgrade, '0020_grammar_favorites')
        index = next(item for item in inspect(engine).get_indexes('user_sessions') if item['name']=='ix_user_sessions_user_id')
        assert index['unique']
        with engine.connect() as conn:
            assert conn.execute(text('SELECT * FROM user_sessions')).one() == before
            assert conn.execute(text('PRAGMA foreign_key_check')).all() == []
    finally:
        engine.dispose()
