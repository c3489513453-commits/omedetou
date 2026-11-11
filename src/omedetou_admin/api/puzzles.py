from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select

from ..models import Puzzle, PuzzleAsset, PuzzleReward, PuzzleVersion
from ..puzzle_service import generate_version_assets
from ..puzzle_storage import PuzzleStorageError


router = APIRouter(prefix="/api/puzzles", tags=["puzzles"])
assets_router = APIRouter(prefix="/api/puzzle-assets", tags=["puzzles"])


class CreatePuzzleRequest(BaseModel):
    year_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    name: str = Field(min_length=1, max_length=256)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()


class CropRequest(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    size: int = Field(gt=0)


class ConfigurePuzzleRequest(CreatePuzzleRequest, CropRequest):
    asset_id: int = Field(gt=0)


class EditPuzzleRequest(CreatePuzzleRequest):
    pass


def current_month(request: Request) -> str:
    configured = getattr(request.app.state, "puzzle_current_month", None)
    china_standard_time = timezone(timedelta(hours=8))
    return configured or datetime.now(china_standard_time).strftime("%Y-%m")


def ensure_editable(puzzle: Puzzle, request: Request) -> str:
    month = current_month(request)
    if puzzle.year_month < month:
        raise HTTPException(status_code=409, detail="历史月份已锁定")
    return month


def asset_payload(asset: PuzzleAsset) -> dict:
    return {
        "id": asset.id,
        "original_filename": asset.original_filename,
        "format": asset.image_format,
        "width": asset.width,
        "height": asset.height,
        "preview_url": f"/api/puzzle-assets/{asset.id}/preview?v={asset.relative_path.rsplit('/', 1)[-1]}",
        "created_at": asset.created_at,
    }


@assets_router.get("")
def list_assets(request: Request):
    with request.app.state.session_factory() as db:
        assets = list(db.scalars(select(PuzzleAsset).order_by(PuzzleAsset.created_at.desc(), PuzzleAsset.id.desc())))
        return {"items": [asset_payload(asset) for asset in assets]}


@assets_router.post("")
def upload_asset(request: Request, file: UploadFile = File(...)):
    try:
        upload = request.app.state.puzzle_storage.store_upload(file.file, file.filename or "puzzle")
    except PuzzleStorageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    with request.app.state.session_factory.begin() as db:
        asset = PuzzleAsset(
            original_filename=file.filename or "puzzle",
            relative_path=upload.relative_path,
            image_format=upload.format,
            width=upload.width,
            height=upload.height,
        )
        db.add(asset)
        db.flush()
        return asset_payload(asset)


@assets_router.get("/{asset_id}/preview")
def preview_asset(asset_id: int, request: Request):
    with request.app.state.session_factory() as db:
        asset = db.get(PuzzleAsset, asset_id)
        if asset is None:
            raise HTTPException(status_code=404, detail="图片素材不存在")
        path = request.app.state.puzzle_storage.resolve(asset.relative_path)
        if not path.is_file():
            raise HTTPException(status_code=404, detail="图片素材文件不存在")
        return FileResponse(path, headers={"Cache-Control": "private, max-age=3600"})


@assets_router.delete("/{asset_id}")
def delete_asset(asset_id: int, request: Request):
    relative_path = None
    with request.app.state.session_factory.begin() as db:
        asset = db.get(PuzzleAsset, asset_id)
        if asset is None:
            raise HTTPException(status_code=404, detail="图片素材不存在")
        if db.scalar(select(PuzzleVersion).where(PuzzleVersion.asset_id == asset.id)) is not None:
            raise HTTPException(status_code=409, detail="已配置的图片请删除对应月份")
        relative_path = asset.relative_path
        db.delete(asset)
    request.app.state.puzzle_storage.resolve(relative_path).unlink(missing_ok=True)
    return {"id": asset_id, "deleted": True}


def version_payload(version: PuzzleVersion, request: Request) -> dict:
    storage = request.app.state.puzzle_storage
    return {
        "id": version.id,
        "version_number": version.version_number,
        "asset_id": version.asset_id,
        "status": version.status,
        "crop": version.crop,
        "piece_count": len(version.pieces),
        "master_url": storage.versioned_public_path(version.master_path, version.source_path) if version.master_path else None,
        "thumbnail_url": (f"/api/puzzles/versions/{version.id}/thumbnail?" +
                          storage.versioned_public_path(version.thumbnail_path, version.source_path).split('?', 1)[1]) if version.thumbnail_path else None,
        "created_at": version.created_at,
        "published_at": version.published_at,
    }


@router.get("")
def list_puzzles(request: Request):
    with request.app.state.session_factory() as db:
        puzzles = list(db.scalars(select(Puzzle).order_by(Puzzle.year_month.desc())))
        return {"items": [{"id": item.id, "name": item.name, "year_month": item.year_month, "versions": [version_payload(version, request) for version in item.versions]} for item in puzzles]}


@router.get('/versions/{version_id}/thumbnail')
def preview_version(version_id: int, request: Request):
    # This route is covered by the local-admin boundary. Learning image routes
    # keep their account authentication, including for published puzzles.
    with request.app.state.session_factory() as db:
        version = db.get(PuzzleVersion, version_id)
        if version is None or not version.thumbnail_path:
            raise HTTPException(status_code=404, detail='拼图预览不存在')
        path = request.app.state.puzzle_storage.resolve(version.thumbnail_path)
        if not path.is_file():
            raise HTTPException(status_code=404, detail='拼图预览文件不存在')
        return FileResponse(path, media_type='image/webp', headers={'Cache-Control': 'private, max-age=3600'})


@router.post("")
def create_puzzle(payload: CreatePuzzleRequest, request: Request):
    with request.app.state.session_factory.begin() as db:
        if db.scalar(select(Puzzle).where(Puzzle.year_month == payload.year_month)) is not None:
            raise HTTPException(status_code=409, detail="该月份已存在拼图")
        puzzle = Puzzle(name=payload.name, year_month=payload.year_month)
        db.add(puzzle)
        db.flush()
        return {"id": puzzle.id, "name": puzzle.name, "year_month": puzzle.year_month}


@router.post("/configure")
def configure_puzzle(payload: ConfigurePuzzleRequest, request: Request):
    with request.app.state.session_factory.begin() as db:
        asset = db.get(PuzzleAsset, payload.asset_id)
        if asset is None:
            raise HTTPException(status_code=404, detail="图片素材不存在")
        if db.scalar(select(Puzzle).where(Puzzle.year_month == payload.year_month)) is not None:
            raise HTTPException(status_code=409, detail="该月份已存在拼图")
        puzzle = Puzzle(name=payload.name, year_month=payload.year_month)
        version = PuzzleVersion(
            asset_id=asset.id,
            version_number=1,
            status="draft",
            source_path=asset.relative_path,
            crop={"x": payload.x, "y": payload.y, "size": payload.size},
        )
        puzzle.versions.append(version)
        db.add(puzzle)
        db.flush()
        try:
            manifest = generate_version_assets(db, request.app.state.puzzle_storage, version)
        except (PuzzleStorageError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        response = version_payload(version, request)
        response["pieces"] = manifest["pieces"]
        return response


@router.patch("/{puzzle_id}")
def edit_puzzle(puzzle_id: int, payload: EditPuzzleRequest, request: Request):
    with request.app.state.session_factory.begin() as db:
        puzzle = db.get(Puzzle, puzzle_id)
        if puzzle is None:
            raise HTTPException(status_code=404, detail="拼图月份不存在")
        month = ensure_editable(puzzle, request)
        if puzzle.year_month == month and payload.year_month != puzzle.year_month:
            raise HTTPException(status_code=409, detail="当月拼图不能修改生效月份")
        if payload.year_month < month:
            raise HTTPException(status_code=409, detail="不能改为已经结束的月份")
        duplicate = db.scalar(
            select(Puzzle).where(Puzzle.year_month == payload.year_month, Puzzle.id != puzzle.id)
        )
        if duplicate is not None:
            raise HTTPException(status_code=409, detail="该月份已存在拼图")
        puzzle.name = payload.name
        puzzle.year_month = payload.year_month
        db.flush()
        return {"id": puzzle.id, "name": puzzle.name, "year_month": puzzle.year_month}


@router.delete("/{puzzle_id}")
def delete_future_puzzle(puzzle_id: int, request: Request):
    asset_id = None
    source_path = None
    version_ids = []
    with request.app.state.session_factory.begin() as db:
        puzzle = db.get(Puzzle, puzzle_id)
        if puzzle is None:
            raise HTTPException(status_code=404, detail="拼图月份不存在")
        if puzzle.year_month <= current_month(request):
            raise HTTPException(status_code=409, detail="当月和历史月份不可删除")
        versions = list(puzzle.versions)
        if versions:
            asset_id = versions[-1].asset_id
            source_path = versions[-1].source_path
            version_ids = [version.id for version in versions]
        db.delete(puzzle)
        db.flush()
        if asset_id is not None:
            asset = db.get(PuzzleAsset, asset_id)
            if asset is not None:
                db.delete(asset)
    for version_id in version_ids:
        request.app.state.puzzle_storage.remove_draft(version_id)
    if source_path:
        request.app.state.puzzle_storage.resolve(source_path).unlink(missing_ok=True)
    return {"id": puzzle_id, "deleted": True}


@router.post("/{puzzle_id}/replace")
def replace_puzzle_image(puzzle_id: int, request: Request, file: UploadFile = File(...)):
    with request.app.state.session_factory.begin() as db:
        puzzle = db.get(Puzzle, puzzle_id)
        if puzzle is None:
            raise HTTPException(status_code=404, detail="拼图月份不存在")
        ensure_editable(puzzle, request)
        version = puzzle.versions[-1] if puzzle.versions else None
        if version is None or version.asset_id is None:
            raise HTTPException(status_code=409, detail="该拼图没有可替换的图片素材")
        asset = db.get(PuzzleAsset, version.asset_id)
        if asset is None:
            raise HTTPException(status_code=409, detail="原图片素材不存在")
        try:
            upload = request.app.state.puzzle_storage.store_upload(file.file, file.filename or "puzzle")
        except PuzzleStorageError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        asset.original_filename = file.filename or "puzzle"
        asset.relative_path = upload.relative_path
        asset.image_format = upload.format
        asset.width = upload.width
        asset.height = upload.height
        size = min(upload.width, upload.height)
        version.source_path = upload.relative_path
        version.crop = {"x": (upload.width - size) // 2, "y": (upload.height - size) // 2, "size": size}
        previous_status = version.status
        version.status = "draft"
        try:
            manifest = generate_version_assets(
                db,
                request.app.state.puzzle_storage,
                version,
                replace_existing=True,
            )
        except (PuzzleStorageError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        version.status = previous_status
        response = version_payload(version, request)
        response["pieces"] = manifest["pieces"]
        return response


@router.post("/{puzzle_id}/versions")
def upload_version(puzzle_id: int, request: Request, file: UploadFile = File(...)):
    with request.app.state.session_factory.begin() as db:
        puzzle = db.get(Puzzle, puzzle_id)
        if puzzle is None:
            raise HTTPException(status_code=404, detail="拼图月份不存在")
        if any(version.status == "published" for version in puzzle.versions):
            raise HTTPException(status_code=409, detail="已发布月份不可替换")
        try:
            upload = request.app.state.puzzle_storage.store_upload(file.file, file.filename or "puzzle")
        except PuzzleStorageError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        version = PuzzleVersion(
            version_number=max((item.version_number for item in puzzle.versions), default=0) + 1,
            status="draft",
            source_path=upload.relative_path,
            crop={},
        )
        puzzle.versions.append(version)
        db.flush()
        return version_payload(version, request)


@router.post("/versions/{version_id}/generate")
def generate_version(version_id: int, payload: CropRequest, request: Request):
    with request.app.state.session_factory.begin() as db:
        version = db.get(PuzzleVersion, version_id)
        if version is None:
            raise HTTPException(status_code=404, detail="拼图版本不存在")
        if version.status != "draft":
            raise HTTPException(status_code=409, detail="已发布版本不可修改")
        if version.manifest_path:
            request.app.state.puzzle_storage.remove_draft(version.id)
        version.crop = payload.model_dump()
        try:
            manifest = generate_version_assets(db, request.app.state.puzzle_storage, version)
        except (PuzzleStorageError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        response = version_payload(version, request)
        response["pieces"] = manifest["pieces"]
        return response


@router.post("/versions/{version_id}/publish")
def publish_version(version_id: int, request: Request):
    with request.app.state.session_factory.begin() as db:
        version = db.get(PuzzleVersion, version_id)
        if version is None:
            raise HTTPException(status_code=404, detail="拼图版本不存在")
        if version.status == "published":
            return version_payload(version, request)
        if len(version.pieces) != 25 or not version.manifest_path:
            raise HTTPException(status_code=409, detail="请先完整生成 25 块拼图")
        try:
            request.app.state.puzzle_storage.validate_manifest({
                "grid": {"rows": 5, "columns": 5},
                "master": {"path": version.master_path},
                "thumbnail": {"path": version.thumbnail_path},
                "manifest_path": version.manifest_path,
                "pieces": [{"path": piece.image_path} for piece in version.pieces],
            })
        except PuzzleStorageError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        version.status = "published"
        version.published_at = datetime.now(timezone.utc)
        db.flush()
        return version_payload(version, request)


@router.post("/{puzzle_id}/deactivate")
def deactivate_puzzle(puzzle_id: int, request: Request):
    with request.app.state.session_factory.begin() as db:
        puzzle = db.get(Puzzle, puzzle_id)
        if puzzle is None:
            raise HTTPException(status_code=404, detail="拼图月份不存在")
        if puzzle.year_month <= current_month(request):
            raise HTTPException(status_code=409, detail="只有未来月份可以取消发布")
        for version in puzzle.versions:
            if version.status == "published":
                version.status = "withdrawn"
        return {"id": puzzle.id, "status": "withdrawn"}


@router.get("/rewards")
def list_reward_records(request: Request):
    with request.app.state.session_factory() as db:
        rewards = list(db.scalars(select(PuzzleReward).order_by(PuzzleReward.awarded_at.desc())))
        return {"items": [{"id": item.id, "user_id": item.user_id, "year_month": item.year_month, "local_date": item.local_date, "piece_id": item.piece_id, "practice_session_id": item.practice_session_id, "awarded_at": item.awarded_at} for item in rewards]}
