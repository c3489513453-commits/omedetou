from pathlib import Path

import pytest

from omedetou_admin.config import Settings
from omedetou_admin.db import create_engine_for, migrate_database, session_factory


@pytest.fixture
def runtime_root(tmp_path: Path) -> Path:
    root = tmp_path / "admin-runtime"
    root.mkdir()
    return root


@pytest.fixture
def db_session(runtime_root: Path):
    settings = Settings.from_env(project_root=runtime_root)
    engine = create_engine_for(settings)
    migrate_database(engine)
    factory = session_factory(engine)
    with factory() as session:
        yield session
