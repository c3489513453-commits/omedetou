from __future__ import annotations

from sqlalchemy.orm import Session

from .models import PuzzlePiece, PuzzleVersion
from .puzzle_storage import PuzzleStorage


def generate_version_assets(
    session: Session,
    storage: PuzzleStorage,
    version: PuzzleVersion,
    *,
    replace_existing: bool = False,
) -> dict:
    if version.status != "draft" or not version.source_path:
        raise ValueError("only an uploaded draft can be generated")
    manifest = storage.generate_version(
        version.source_path,
        version.crop,
        version.id,
        replace_existing=replace_existing,
    )
    version.master_path = manifest["master"]["path"]
    version.thumbnail_path = manifest["thumbnail"]["path"]
    version.manifest_path = manifest["manifest_path"]
    version.generator_version = manifest["generator_version"]
    existing = {piece.piece_id: piece for piece in version.pieces}
    generated_ids = set()
    for item in manifest["pieces"]:
        generated_ids.add(item["piece_id"])
        piece = existing.get(item["piece_id"])
        if piece is None:
            piece = PuzzlePiece(piece_id=item["piece_id"])
            version.pieces.append(piece)
        piece.row = item["row"]
        piece.column = item["column"]
        piece.image_path = item["path"]
        piece.edges = item["edges"]
    version.pieces[:] = [piece for piece in version.pieces if piece.piece_id in generated_ids]
    session.flush()
    return manifest
