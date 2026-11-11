import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database


ACCOUNT_TABLES = {
    "user_sessions", "account_tokens", "user_preferences", "user_wrong_answers",
    "auth_rate_limits", "security_audit_events",
}


def run_revision(engine, operation, revision):
    config = Config("alembic.ini")
    config.set_main_option("script_location", "alembic")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        operation(config, revision)


@pytest.fixture
def legacy_engine(runtime_root):
    engine = create_engine_for(Settings.from_env(project_root=runtime_root))
    run_revision(engine, command.upgrade, "0008")
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO learning_users VALUES ('default-local-user', 'active', '2026-10-08 10:00:00')"))
        connection.execute(text("INSERT INTO practice_sessions (id,user_id,practice_type,level,status,content_fingerprint,started_at,last_activity_at) VALUES ('legacy-session','default-local-user','meaning','N5','completed','fingerprint','2026-10-08 10:00:00','2026-10-08 10:00:00')"))
        connection.execute(text("INSERT INTO puzzles (id,name,year_month,created_at) VALUES (1,'October','2026-10','2026-10-08 10:00:00')"))
        connection.execute(text("INSERT INTO puzzle_versions (id,puzzle_id,version_number,status,crop,generator_version,created_at) VALUES (1,1,1,'published','{}','puzzle-v1','2026-10-08 10:00:00')"))
        connection.execute(text("INSERT INTO puzzle_rewards (user_id,local_date,year_month,puzzle_version_id,piece_id,practice_session_id,awarded_at) VALUES ('default-local-user','2026-10-08','2026-10',1,'piece-00','legacy-session','2026-10-08 10:00:00')"))
        connection.execute(text("INSERT INTO learning_day_summaries (user_id,local_date,completed_questions,qualified_by_count,qualified_by_reward,last_learning_at) VALUES ('default-local-user','2026-10-08',0,0,1,'2026-10-08 10:00:00')"))
    yield engine
    engine.dispose()


def test_upgrade_preserves_legacy_identity_without_credentials(legacy_engine):
    migrate_database(legacy_engine)
    assert ACCOUNT_TABLES <= set(inspect(legacy_engine).get_table_names())
    with legacy_engine.connect() as connection:
        row = connection.execute(text("SELECT * FROM learning_users")).mappings().one()
        assert row["id"] == "default-local-user"
        assert row["status"] == "pending_verification"
        for name in ("email", "normalized_email", "password_hash", "nickname", "avatar_key", "email_verified_at", "deletion_requested_at"):
            assert row[name] is None
        assert row["updated_at"] == row["created_at"]
        assert connection.execute(text("SELECT user_id FROM practice_sessions")).scalar_one() == row["id"]


def test_checkpoint_migration_preserves_existing_items_and_retries(legacy_engine):
    migrate_database(legacy_engine)
    run_revision(legacy_engine, command.downgrade, '0009')
    with legacy_engine.begin() as connection:
        connection.execute(text("INSERT INTO practice_session_items (session_id,question_id,position,status) VALUES ('legacy-session','card::0',0,'pending')"))
    migrate_database(legacy_engine)
    migrate_database(legacy_engine)
    with legacy_engine.connect() as connection:
        row = connection.execute(text('SELECT question_id,status,first_wrong_at FROM practice_session_items')).one()
        assert tuple(row) == ('card::0', 'pending', None)
        assert connection.execute(text('PRAGMA foreign_key_check')).all() == []


def test_checkpoint_migration_rolls_back_column_and_version_on_failure(legacy_engine):
    migrate_database(legacy_engine)
    run_revision(legacy_engine, command.downgrade, '0009')
    with legacy_engine.connect() as connection:
        connection.exec_driver_sql('PRAGMA foreign_keys=OFF'); connection.commit()
        connection.execute(text("UPDATE practice_sessions SET user_id='missing'")); connection.commit()
        connection.exec_driver_sql('PRAGMA foreign_keys=ON'); connection.commit()
    with pytest.raises(RuntimeError, match='invalid foreign-key references'):
        migrate_database(legacy_engine)
    assert 'first_wrong_at' not in {column['name'] for column in inspect(legacy_engine).get_columns('practice_session_items')}
    with legacy_engine.begin() as connection:
        assert connection.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == '0009'
        connection.execute(text("UPDATE practice_sessions SET user_id='default-local-user'"))
    migrate_database(legacy_engine)
    assert 'first_wrong_at' in {column['name'] for column in inspect(legacy_engine).get_columns('practice_session_items')}


def test_upgrade_preserves_preexisting_disabled_state(legacy_engine):
    with legacy_engine.begin() as connection:
        connection.execute(text("INSERT INTO learning_users VALUES ('disabled-owner', 'disabled', '2026-10-08 10:00:00')"))
    migrate_database(legacy_engine)
    with legacy_engine.connect() as connection:
        assert connection.execute(text("SELECT status FROM learning_users WHERE id='disabled-owner'")).scalar_one() == "disabled"


def test_runtime_connections_enforce_foreign_keys(runtime_root):
    engine = create_engine_for(Settings.from_env(project_root=runtime_root))
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    engine.dispose()
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    engine.dispose()


def test_migration_detects_legacy_orphans_and_restores_runtime_enforcement(legacy_engine):
    with legacy_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        connection.execute(text("UPDATE practice_sessions SET user_id='missing-owner'"))
        connection.commit()
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()
        schema_before = connection.execute(text("SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name")).all()
    with pytest.raises(RuntimeError, match="invalid foreign-key references"):
        migrate_database(legacy_engine)
    with legacy_engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        assert not any(name.startswith("_alembic_tmp_") for name in inspect(connection).get_table_names())
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0008"
        assert connection.execute(text("SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name")).all() == schema_before
        assert connection.execute(text("SELECT status FROM learning_users WHERE id='default-local-user'")).scalar_one() == "active"
        assert connection.execute(text("SELECT practice_session_id FROM puzzle_rewards")).scalar_one() == "legacy-session"
        connection.execute(text("INSERT INTO learning_users VALUES ('missing-owner', 'active', '2026-10-08 10:00:00')"))
        connection.commit()
    migrate_database(legacy_engine)
    with legacy_engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0021_three_device_sessions"
        assert ACCOUNT_TABLES <= set(inspect(connection).get_table_names())
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []
        assert not any(name.startswith("_alembic_tmp_") for name in inspect(connection).get_table_names())
        assert connection.execute(text("SELECT user_id FROM practice_sessions")).scalar_one() == "missing-owner"
        assert connection.execute(text("SELECT practice_session_id FROM puzzle_rewards")).scalar_one() == "legacy-session"


def test_reward_and_qualified_day_survive_session_deletion(legacy_engine):
    migrate_database(legacy_engine)
    with legacy_engine.begin() as connection:
        connection.execute(text("DELETE FROM practice_sessions WHERE id='legacy-session'"))
        reward = connection.execute(text("SELECT user_id, practice_session_id, piece_id FROM puzzle_rewards")).one()
        assert tuple(reward) == ("default-local-user", None, "piece-00")
        assert connection.execute(text("SELECT qualified_by_reward FROM learning_day_summaries")).scalar_one() == 1
    foreign_key = next(fk for fk in inspect(legacy_engine).get_foreign_keys("puzzle_rewards") if fk["constrained_columns"] == ["practice_session_id"])
    assert foreign_key["options"]["ondelete"] == "SET NULL"


def test_downgrade_restores_0008_and_keeps_existing_rewards(legacy_engine):
    migrate_database(legacy_engine)
    # SQLite batch recreation must run with FK enforcement temporarily off.
    with legacy_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        with connection.begin():
            command.downgrade(config, "0008")
    assert not (ACCOUNT_TABLES & set(inspect(legacy_engine).get_table_names()))
    assert {column["name"] for column in inspect(legacy_engine).get_columns("learning_users")} == {"id", "status", "created_at"}
    with legacy_engine.connect() as connection:
        assert connection.execute(text("SELECT practice_session_id FROM puzzle_rewards")).scalar_one() == "legacy-session"
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0008"


def test_downgrade_refuses_to_discard_detached_rewards(legacy_engine):
    migrate_database(legacy_engine)
    with legacy_engine.begin() as connection:
        connection.execute(text("DELETE FROM practice_sessions"))
    with pytest.raises(RuntimeError, match="detached puzzle rewards"):
        run_revision(legacy_engine, command.downgrade, "0008")
    with legacy_engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM puzzle_rewards")).scalar_one() == 1
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0021_three_device_sessions"
