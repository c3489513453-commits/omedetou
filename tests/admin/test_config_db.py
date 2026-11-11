from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database


def test_settings_keep_runtime_files_under_managed_root(runtime_root: Path) -> None:
    settings = Settings.from_env(project_root=runtime_root)

    assert settings.database_url == f"sqlite:///{(runtime_root / 'data/admin/admin.sqlite3').as_posix()}"
    assert settings.upload_root == runtime_root / "data/admin/uploads"
    assert settings.generated_root == runtime_root / "output/admin/generated"
    assert settings.backup_root == runtime_root / "output/admin/backups"
    assert settings.audio_root == runtime_root / "data/audio"
    assert settings.puzzle_root == runtime_root / "data/puzzles"
    assert settings.host == "127.0.0.1"


def test_initial_migration_creates_required_tables(runtime_root: Path) -> None:
    settings = Settings.from_env(project_root=runtime_root)
    engine = create_engine_for(settings)

    migrate_database(engine)

    assert set(inspect(engine).get_table_names()) == {
        "alembic_version",
        "grammar_favorites",
        "account_tokens",
        "audio_assets",
        "audio_job_items",
        "audio_jobs",
        "auth_rate_limits",
        "card_versions",
        "cards",
        "grammar_releases",
        "comprehensive_rounds",
        "connection_candidates",
        "connection_exercise_versions",
        "connection_exercises",
        "connection_generation_jobs",
        "connection_publications",
        "connection_raw_candidates",
        "connection_review_issues",
        "import_conflicts",
        "import_batches",
        "learning_day_summaries",
        "learning_users",
        "practice_session_items",
        "practice_sessions",
        "processing_jobs",
        "puzzle_assets",
        "puzzle_pieces",
        "puzzle_rewards",
        "puzzle_versions",
        "puzzles",
        "review_issues",
        "security_audit_events",
        "source_files",
        "textbooks",
        "textbook_materials",
        "textbook_upload_attempts",
        "user_textbook_plans",
        "user_textbook_selections",
        "user_puzzle_progress",
        "user_preferences",
        "user_sessions",
        "user_wrong_answers",
    }


def test_health_endpoint_reports_ready(runtime_root: Path) -> None:
    settings = Settings.from_env(project_root=runtime_root)

    with TestClient(create_app(settings)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
