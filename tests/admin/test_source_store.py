from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest
from sqlalchemy import func, select

from omedetou_admin.models import SourceFile
from omedetou_admin.source_store import SourceStorageError, SourceStore


class BrokenStream:
    def __init__(self) -> None:
        self.calls = 0

    def read(self, size: int = -1) -> bytes:
        self.calls += 1
        if self.calls == 1:
            return b"partial"
        raise OSError("connection lost")


def store_for(db_session, runtime_root: Path) -> SourceStore:
    return SourceStore(db_session, runtime_root / "uploads", chunk_bytes=4)


def test_same_content_reuses_one_physical_source(db_session, runtime_root: Path) -> None:
    store = store_for(db_session, runtime_root)
    first = store.save(BytesIO(b"pdf-content"), "first.pdf", "application/pdf", 100)
    second = store.save(BytesIO(b"pdf-content"), "renamed.pdf", "application/pdf", 100)

    assert first.sha256 == second.sha256
    assert first.path == second.path
    assert first.reused is False
    assert second.reused is True
    assert db_session.scalar(select(func.count()).select_from(SourceFile)) == 1
    assert first.path.read_bytes() == b"pdf-content"


def test_same_name_with_different_content_creates_separate_sources(db_session, runtime_root: Path) -> None:
    store = store_for(db_session, runtime_root)
    first = store.save(BytesIO(b"version-one"), "book.pdf", "application/pdf", 100)
    second = store.save(BytesIO(b"version-two"), "book.pdf", "application/pdf", 100)

    assert first.sha256 != second.sha256
    assert first.path != second.path
    assert db_session.scalar(select(func.count()).select_from(SourceFile)) == 2


@pytest.mark.parametrize(
    ("filename", "media"),
    [("book.pdf", "application/pdf"), ("map.xmind", "application/xmind")],
)
def test_allowed_source_extensions(db_session, runtime_root: Path, filename: str, media: str) -> None:
    stored = store_for(db_session, runtime_root).save(BytesIO(b"valid"), filename, media, 100)
    assert stored.path.suffix == Path(filename).suffix


@pytest.mark.parametrize(
    ("filename", "media"),
    [("book.txt", "application/pdf"), ("map.pdf", "application/xmind")],
)
def test_rejects_extension_that_does_not_match_media(db_session, runtime_root: Path, filename: str, media: str) -> None:
    with pytest.raises(SourceStorageError, match="文件格式"):
        store_for(db_session, runtime_root).save(BytesIO(b"invalid"), filename, media, 100)


def test_oversized_upload_is_removed(db_session, runtime_root: Path) -> None:
    root = runtime_root / "uploads"
    with pytest.raises(SourceStorageError, match="大小限制"):
        SourceStore(db_session, root, chunk_bytes=4).save(BytesIO(b"12345"), "book.pdf", "application/pdf", 4)
    assert list(root.rglob("*")) == []
    assert db_session.scalar(select(func.count()).select_from(SourceFile)) == 0


def test_interrupted_upload_is_removed_and_not_reusable(db_session, runtime_root: Path) -> None:
    root = runtime_root / "uploads"
    with pytest.raises(OSError, match="connection lost"):
        SourceStore(db_session, root, chunk_bytes=4).save(BrokenStream(), "book.pdf", "application/pdf", 100)
    assert list(root.rglob("*")) == []
    assert db_session.scalar(select(func.count()).select_from(SourceFile)) == 0
