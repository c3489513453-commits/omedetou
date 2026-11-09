from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database


EXERCISE_TABLES = {
    "connection_candidates",
    "connection_generation_jobs",
    "connection_raw_candidates",
    "connection_exercises",
    "connection_exercise_versions",
    "connection_publications",
    "connection_review_issues",
}


def alembic_config(engine):
    config = Config("alembic.ini")
    config.set_main_option("script_location", "alembic")
    config.attributes["connection"] = engine.connect()
    return config


def test_connection_migration_adds_seven_isolated_tables(runtime_root):
    engine = create_engine_for(Settings.from_env(project_root=runtime_root))
    migrate_database(engine)
    tables = set(inspect(engine).get_table_names())
    assert EXERCISE_TABLES <= tables
    assert {"cards", "card_versions", "review_issues"} <= tables

def test_connection_migration_downgrade_and_reupgrade_keeps_card_tables(runtime_root):
    engine = create_engine_for(Settings.from_env(project_root=runtime_root))
    migrate_database(engine)
    config = alembic_config(engine)
    try:
        command.downgrade(config, "0004")
    finally:
        config.attributes["connection"].close()
    tables = set(inspect(engine).get_table_names())
    assert not (EXERCISE_TABLES & tables)
    assert {"cards", "card_versions", "review_issues"} <= tables
    config = alembic_config(engine)
    try:
        command.upgrade(config, "head")
    finally:
        config.attributes["connection"].close()
    assert EXERCISE_TABLES <= set(inspect(engine).get_table_names())
