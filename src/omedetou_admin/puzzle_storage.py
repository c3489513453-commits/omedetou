from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import json
from pathlib import Path
import random
import shutil
from typing import BinaryIO
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError


class PuzzleStorageError(ValueError):
    pass


@dataclass(frozen=True)
class StoredPuzzleUpload:
    relative_path: str
    format: str
    width: int
    height: int


class PuzzleStorage:
    SUPPORTED_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}

    def __init__(self, root: Path, *, max_upload_bytes: int = 20 * 1024 * 1024, max_pixels: int = 25_000_000) -> None:
        self.root = root.resolve()
        self.max_upload_bytes = max_upload_bytes
        self.max_pixels = max_pixels
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise PuzzleStorageError("puzzle path is outside storage")
        return candidate

    def version_path(self, version_id: int) -> Path:
        return self.root / "versions" / str(version_id)

    def store_upload(self, stream: BinaryIO, filename: str) -> StoredPuzzleUpload:
        data = stream.read(self.max_upload_bytes + 1)
        if len(data) > self.max_upload_bytes:
            raise PuzzleStorageError("image exceeds upload limit")
        try:
            with Image.open(BytesIO(data)) as opened:
                opened.verify()
            with Image.open(BytesIO(data)) as opened:
                image = ImageOps.exif_transpose(opened)
                image.load()
                image_format = (opened.format or "").upper()
                width, height = image.size
        except (UnidentifiedImageError, OSError, SyntaxError) as exc:
            raise PuzzleStorageError("invalid image") from exc
        if image_format not in self.SUPPORTED_FORMATS:
            raise PuzzleStorageError("unsupported image format")
        if width * height > self.max_pixels:
            raise PuzzleStorageError("image pixel limit exceeded")
        upload_dir = self.root / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        suffix = self.SUPPORTED_FORMATS[image_format]
        target = upload_dir / f"{uuid4().hex}{suffix}"
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_bytes(data)
        temporary.replace(target)
        return StoredPuzzleUpload(target.relative_to(self.root).as_posix(), image_format, width, height)

    def generate_version(self, source: str, crop: dict[str, int], version_id: int, *, replace_existing: bool = False) -> dict:
        source_path = self.resolve(source)
        if not source_path.is_file():
            raise PuzzleStorageError("source image is missing")
        target = self.version_path(version_id)
        temporary = target.parent / f".{version_id}-{uuid4().hex}.tmp"
        if target.exists() and not replace_existing:
            raise PuzzleStorageError("version assets already exist")
        backup = target.parent / f".{version_id}-{uuid4().hex}.backup"
        try:
            with Image.open(source_path) as opened:
                image = ImageOps.exif_transpose(opened).convert("RGB")
            x, y, size = (int(crop[key]) for key in ("x", "y", "size"))
            if x < 0 or y < 0 or size <= 0 or x + size > image.width or y + size > image.height:
                raise PuzzleStorageError("crop must be a square inside the image")
            master = image.crop((x, y, x + size, y + size)).resize((1000, 1000), Image.Resampling.LANCZOS)
            temporary.mkdir(parents=True, exist_ok=False)
            master_path = temporary / "master.webp"
            thumbnail_path = temporary / "thumbnail.webp"
            master.save(master_path, "WEBP", quality=92, method=6)
            master.resize((300, 300), Image.Resampling.LANCZOS).save(thumbnail_path, "WEBP", quality=85, method=6)
            edges = self._edges(version_id)
            pieces = []
            pieces_dir = temporary / "pieces"
            pieces_dir.mkdir()
            for row in range(5):
                for column in range(5):
                    piece_id = f"r{row + 1}c{column + 1}"
                    piece_path = pieces_dir / f"{piece_id}.webp"
                    master.crop((column * 200, row * 200, (column + 1) * 200, (row + 1) * 200)).save(
                        piece_path, "WEBP", quality=92, method=6
                    )
                    pieces.append(
                        {
                            "piece_id": piece_id,
                            "row": row,
                            "column": column,
                            "path": f"versions/{version_id}/pieces/{piece_id}.webp",
                            "edges": edges[(row, column)],
                        }
                    )
            manifest = {
                "version_id": version_id,
                "generator_version": "puzzle-v1",
                "grid": {"rows": 5, "columns": 5},
                "crop": {"x": x, "y": y, "size": size},
                "master": {"path": f"versions/{version_id}/master.webp", "width": 1000, "height": 1000},
                "thumbnail": {"path": f"versions/{version_id}/thumbnail.webp", "width": 300, "height": 300},
                "pieces": pieces,
                "manifest_path": f"versions/{version_id}/manifest.json",
            }
            (temporary / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                target.replace(backup)
            try:
                temporary.replace(target)
                self.validate_manifest(manifest)
            except Exception:
                shutil.rmtree(target, ignore_errors=True)
                if backup.exists():
                    backup.replace(target)
                raise
            shutil.rmtree(backup, ignore_errors=True)
            return manifest
        except PuzzleStorageError:
            shutil.rmtree(temporary, ignore_errors=True)
            raise
        except Exception as exc:
            shutil.rmtree(temporary, ignore_errors=True)
            if backup.exists() and not target.exists():
                backup.replace(target)
            raise PuzzleStorageError("could not generate puzzle assets") from exc

    def validate_manifest(self, manifest: dict) -> None:
        if manifest.get("grid") != {"rows": 5, "columns": 5} or len(manifest.get("pieces", [])) != 25:
            raise PuzzleStorageError("puzzle manifest is incomplete")
        paths = [manifest.get("master", {}).get("path"), manifest.get("thumbnail", {}).get("path"), manifest.get("manifest_path")]
        paths.extend(piece.get("path") for piece in manifest["pieces"])
        if any(not path or not self.resolve(path).is_file() for path in paths):
            raise PuzzleStorageError("puzzle asset is missing")

    def public_path(self, relative_path: str) -> str:
        if not self.resolve(relative_path).is_file():
            raise PuzzleStorageError("puzzle asset is missing")
        return f"/api/learning/puzzle-assets/{relative_path}"

    def versioned_public_path(self, relative_path: str, source_path: str) -> str:
        """Return a stable URL that changes whenever a version's source image changes."""
        revision = Path(source_path).stem
        return f"{self.public_path(relative_path)}?v={revision}"

    def remove_draft(self, version_id: int) -> None:
        shutil.rmtree(self.version_path(version_id), ignore_errors=True)

    @staticmethod
    def _edges(version_id: int) -> dict[tuple[int, int], dict[str, str]]:
        rng = random.Random(version_id)
        result: dict[tuple[int, int], dict[str, str]] = {}
        opposite = {"tab": "blank", "blank": "tab"}
        for row in range(5):
            for column in range(5):
                top = "flat" if row == 0 else opposite[result[(row - 1, column)]["bottom"]]
                left = "flat" if column == 0 else opposite[result[(row, column - 1)]["right"]]
                result[(row, column)] = {
                    "top": top,
                    "right": "flat" if column == 4 else rng.choice(("tab", "blank")),
                    "bottom": "flat" if row == 4 else rng.choice(("tab", "blank")),
                    "left": left,
                }
        return result
