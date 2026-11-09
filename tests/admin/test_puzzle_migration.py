from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database


PUZZLE_TABLES = {
    "learning_users", "practice_sessions", "practice_session_items",
    "learning_day_summaries", "puzzles", "puzzle_versions", "puzzle_pieces",
    "user_puzzle_progress", "puzzle_rewards", "puzzle_assets",
}


def config_for(engine):
    config = Config("alembic.ini")
    config.set_main_option("script_location", "alembic")
    config.attributes["connection"] = engine.connect()
    return config


def test_puzzle_migrations_add_reward_and_asset_tables(runtime_root):
    engine = create_engine_for(Settings.from_env(project_root=runtime_root))
    migrate_database(engine)
    assert PUZZLE_TABLES <= set(inspect(engine).get_table_names())


def test_puzzle_migration_downgrades_to_audio_revision(runtime_root):
    engine = create_engine_for(Settings.from_env(project_root=runtime_root))
    migrate_database(engine)
    config = config_for(engine)
    try:
        command.downgrade(config, "0006")
    finally:
        config.attributes["connection"].close()
    tables = set(inspect(engine).get_table_names())
    assert not (PUZZLE_TABLES & tables)
    assert "audio_assets" in tables
