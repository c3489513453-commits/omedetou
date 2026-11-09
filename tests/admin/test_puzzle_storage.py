from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path

import pytest
from PIL import Image

from omedetou_admin.puzzle_storage import PuzzleStorage, PuzzleStorageError


def image_bytes(fmt: str = "PNG", size: tuple[int, int] = (800, 600)) -> BytesIO:
    stream = BytesIO()
    Image.new("RGB", size, (146, 184, 164)).save(stream, format=fmt)
    stream.seek(0)
    return stream


@pytest.mark.parametrize(("fmt", "filename"), [("PNG", "month.png"), ("JPEG", "month.jpg"), ("WEBP", "month.webp")])
def test_store_upload_accepts_supported_decoded_images(tmp_path: Path, fmt: str, filename: str) -> None:
    storage = PuzzleStorage(tmp_path, max_upload_bytes=2_000_000, max_pixels=1_000_000)

    upload = storage.store_upload(image_bytes(fmt), filename)

    assert upload.relative_path.startswith("uploads/")
    assert upload.format == fmt
    assert upload.width == 800
    assert upload.height == 600
    assert storage.resolve(upload.relative_path).is_file()


def test_store_upload_rejects_fake_image_and_pixel_bomb(tmp_path: Path) -> None:
    storage = PuzzleStorage(tmp_path, max_upload_bytes=2_000_000, max_pixels=10_000)

    with pytest.raises(PuzzleStorageError, match="image"):
        storage.store_upload(BytesIO(b"not an image"), "fake.png")
    with pytest.raises(PuzzleStorageError, match="pixel"):
        storage.store_upload(image_bytes(size=(200, 200)), "large.png")


def test_store_upload_reads_exif_orientation_for_dimensions(tmp_path: Path) -> None:
    stream = BytesIO()
    image = Image.new("RGB", (120, 80), (146, 184, 164))
    exif = image.getexif()
    exif[274] = 6
    image.save(stream, "JPEG", exif=exif)
    stream.seek(0)

    upload = PuzzleStorage(tmp_path).store_upload(stream, "rotated.jpg")

    assert (upload.width, upload.height) == (80, 120)


def test_generate_version_creates_complete_5_by_5_manifest_with_paired_edges(tmp_path: Path) -> None:
    storage = PuzzleStorage(tmp_path)
    upload = storage.store_upload(image_bytes(size=(900, 700)), "month.png")

    manifest = storage.generate_version(
        upload.relative_path,
        {"x": 100, "y": 0, "size": 700},
        version_id=12,
    )

    assert manifest["grid"] == {"rows": 5, "columns": 5}
    assert len(manifest["pieces"]) == 25
    assert storage.resolve(manifest["master"]["path"]).is_file()
    assert storage.resolve(manifest["thumbnail"]["path"]).is_file()
    assert json.loads(storage.resolve(manifest["manifest_path"]).read_text(encoding="utf-8"))["version_id"] == 12
    by_position = {(piece["row"], piece["column"]): piece for piece in manifest["pieces"]}
    opposites = {"tab": "blank", "blank": "tab", "flat": "flat"}
    for row in range(5):
        for column in range(5):
            piece = by_position[(row, column)]
            assert storage.resolve(piece["path"]).is_file()
            if column < 4:
                assert by_position[(row, column + 1)]["edges"]["left"] == opposites[piece["edges"]["right"]]
            if row < 4:
                assert by_position[(row + 1, column)]["edges"]["top"] == opposites[piece["edges"]["bottom"]]


def test_generate_version_validates_square_crop_and_cleans_failed_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    storage = PuzzleStorage(tmp_path)
    upload = storage.store_upload(image_bytes(size=(600, 400)), "month.png")
    with pytest.raises(PuzzleStorageError, match="crop"):
        storage.generate_version(upload.relative_path, {"x": 0, "y": 0, "size": 500}, version_id=4)

    original_save = Image.Image.save
    calls = 0

    def fail_during_save(self: Image.Image, fp: object, *args: object, **kwargs: object) -> None:
        nonlocal calls
        calls += 1
        if calls == 4:
            raise OSError("disk failure")
        original_save(self, fp, *args, **kwargs)

    monkeypatch.setattr(Image.Image, "save", fail_during_save)
    with pytest.raises(PuzzleStorageError, match="generate"):
        storage.generate_version(upload.relative_path, {"x": 100, "y": 0, "size": 400}, version_id=5)
    assert not storage.version_path(5).exists()


def test_public_path_rejects_missing_or_corrupt_manifest_assets(tmp_path: Path) -> None:
    storage = PuzzleStorage(tmp_path)
    upload = storage.store_upload(image_bytes(size=(500, 500)), "month.png")
    manifest = storage.generate_version(upload.relative_path, {"x": 0, "y": 0, "size": 500}, version_id=7)
    missing = manifest["pieces"][0]["path"]
    storage.resolve(missing).unlink()

    with pytest.raises(PuzzleStorageError, match="missing"):
        storage.validate_manifest(manifest)
    with pytest.raises(PuzzleStorageError, match="missing"):
        storage.public_path(missing)
