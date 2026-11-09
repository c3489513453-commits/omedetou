from __future__ import annotations

import hashlib
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import SourceFile


class SourceStorageError(ValueError):
    pass


@dataclass(frozen=True)
class StoredSource:
    record: SourceFile
    sha256: str
    path: Path
    reused: bool


class SourceStore:
    _extensions = {"application/pdf": ".pdf", "application/xmind": ".xmind", "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx"}

    def __init__(self, session: Session, upload_root: Path, *, chunk_bytes: int = 1024 * 1024):
        self.session = session
        self.upload_root = Path(upload_root)
        self.chunk_bytes = chunk_bytes

    def save(
        self,
        stream: BinaryIO,
        filename: str,
        expected_media: str,
        max_bytes: int,
    ) -> StoredSource:
        expected_extension = self._extensions.get(expected_media)
        if expected_extension is None or Path(filename).suffix.lower() != expected_extension:
            raise SourceStorageError("文件格式与所选资料类型不一致")

        self.upload_root.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        digest = hashlib.sha256()
        size = 0
        try:
            with tempfile.NamedTemporaryFile(dir=self.upload_root, prefix="upload-", suffix=".tmp", delete=False) as handle:
                temporary_path = Path(handle.name)
                while True:
                    chunk = stream.read(self.chunk_bytes)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > max_bytes:
                        raise SourceStorageError("文件超过上传大小限制")
                    digest.update(chunk)
                    handle.write(chunk)
                handle.flush()
                os.fsync(handle.fileno())

            sha256 = digest.hexdigest()
            existing = self.session.scalar(select(SourceFile).where(SourceFile.sha256 == sha256))
            if existing is not None:
                existing_path = self.path_for(existing)
                if not existing_path.exists():
                    existing_path.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(temporary_path, existing_path)
                    temporary_path = None
                return StoredSource(existing, sha256, existing_path, reused=True)

            destination = self.upload_root / sha256 / f"source{expected_extension}"
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(temporary_path, destination)
            temporary_path = None
            record = SourceFile(
                filename=Path(filename).name,
                stored_path=str(destination.relative_to(self.upload_root)),
                sha256=sha256,
                media_type=expected_media,
                size_bytes=size,
            )
            self.session.add(record)
            self.session.commit()
            return StoredSource(record, sha256, destination, reused=False)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def path_for(self, source: SourceFile) -> Path:
        path = (self.upload_root / source.stored_path).resolve()
        root = self.upload_root.resolve()
        if not path.is_relative_to(root):
            raise SourceStorageError("资料路径不在上传目录中")
        return path
