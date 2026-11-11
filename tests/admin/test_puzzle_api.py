from __future__ import annotations

from io import BytesIO
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from omedetou_admin.api.puzzles import assets_router, router
import omedetou_admin.api.puzzles as puzzles_api
from omedetou_admin.models import Base
from omedetou_admin.puzzle_storage import PuzzleStorage


def png() -> bytes:
    stream = BytesIO()
    Image.new("RGB", (600, 500), (120, 160, 130)).save(stream, "PNG")
    return stream.getvalue()


def client(tmp_path: Path) -> TestClient:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    app = FastAPI()
    app.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    app.state.puzzle_storage = PuzzleStorage(tmp_path / "puzzles")
    app.state.puzzle_current_month = "2026-10"
    app.include_router(router)
    app.include_router(assets_router)
    return TestClient(app)


def test_upload_only_creates_a_reusable_asset(tmp_path: Path) -> None:
    api = client(tmp_path)
    uploaded = api.post("/api/puzzle-assets", files={"file": ("month.png", png(), "image/png")})

    assert uploaded.status_code == 200
    assert uploaded.json()["original_filename"] == "month.png"
    assert uploaded.json()["width"] == 600
    assert api.get("/api/puzzles").json()["items"] == []
    assert api.get("/api/puzzle-assets").json()["items"][0]["id"] == uploaded.json()["id"]


def test_admin_configures_an_uploaded_asset_then_publishes(tmp_path: Path) -> None:
    api = client(tmp_path)
    asset_id = api.post("/api/puzzle-assets", files={"file": ("month.png", png(), "image/png")}).json()["id"]
    generated = api.post("/api/puzzles/configure", json={"asset_id": asset_id, "year_month": "2026-11", "name": "November", "x": 50, "y": 0, "size": 500})
    version_id = generated.json()["id"]
    published = api.post(f"/api/puzzles/versions/{version_id}/publish")
    listing = api.get("/api/puzzles")

    assert len(generated.json()["pieces"]) == 25
    assert published.json()["status"] == "published"
    assert listing.json()["items"][0]["versions"][0]["piece_count"] == 25
    # Admin previews must not depend on a learner's login cookie.
    preview_url = listing.json()['items'][0]['versions'][0]['thumbnail_url']
    assert preview_url.startswith('/api/puzzles/versions/')
    preview = api.get(preview_url)
    assert preview.status_code == 200
    assert preview.headers['content-type'] == 'image/webp'
    assert api.get('/api/puzzles/versions/999/thumbnail').status_code == 404


def test_future_published_month_can_be_edited_and_replaced(tmp_path: Path) -> None:
    api = client(tmp_path)
    asset_id = api.post("/api/puzzle-assets", files={"file": ("month.png", png(), "image/png")}).json()["id"]
    configured = {"asset_id": asset_id, "year_month": "2026-12", "name": "December", "x": 50, "y": 0, "size": 500}
    generated = api.post("/api/puzzles/configure", json=configured).json()
    version_id = generated["id"]
    api.post(f"/api/puzzles/versions/{version_id}/publish")
    assert api.post("/api/puzzles/configure", json={**configured, "name": "Duplicate"}).status_code == 409
    edited = api.patch("/api/puzzles/1", json={"name": "Winter", "year_month": "2027-01"})
    replaced = api.post("/api/puzzles/1/replace", files={"file": ("replacement.png", png(), "image/png")})

    assert edited.status_code == 200
    assert edited.json()["name"] == "Winter"
    assert edited.json()["year_month"] == "2027-01"
    assert replaced.status_code == 200
    assert replaced.json()["id"] == version_id
    assert replaced.json()["status"] == "published"
    assert replaced.json()["piece_count"] == 25
    assert replaced.json()["thumbnail_url"] != generated["thumbnail_url"]
    assert "?v=" in replaced.json()["thumbnail_url"]


def test_current_month_replacement_preserves_piece_positions_and_blocks_month_change(tmp_path: Path) -> None:
    api = client(tmp_path)
    asset_id = api.post("/api/puzzle-assets", files={"file": ("month.png", png(), "image/png")}).json()["id"]
    configured = {"asset_id": asset_id, "year_month": "2026-10", "name": "October", "x": 50, "y": 0, "size": 500}
    version = api.post("/api/puzzles/configure", json=configured).json()
    api.post(f"/api/puzzles/versions/{version['id']}/publish")
    before = {(piece["piece_id"], piece["row"], piece["column"]) for piece in version["pieces"]}

    renamed = api.patch("/api/puzzles/1", json={"name": "New October", "year_month": "2026-10"})
    moved = api.patch("/api/puzzles/1", json={"name": "New October", "year_month": "2026-11"})
    replaced = api.post("/api/puzzles/1/replace", files={"file": ("new.png", png(), "image/png")})
    after = {(piece["piece_id"], piece["row"], piece["column"]) for piece in replaced.json()["pieces"]}

    assert renamed.status_code == 200
    assert moved.status_code == 409
    assert replaced.status_code == 200
    assert after == before


def test_historical_month_is_fully_locked(tmp_path: Path) -> None:
    api = client(tmp_path)
    asset_id = api.post("/api/puzzle-assets", files={"file": ("month.png", png(), "image/png")}).json()["id"]
    configured = {"asset_id": asset_id, "year_month": "2026-09", "name": "September", "x": 50, "y": 0, "size": 500}
    version_id = api.post("/api/puzzles/configure", json=configured).json()["id"]
    api.post(f"/api/puzzles/versions/{version_id}/publish")

    assert api.patch("/api/puzzles/1", json={"name": "Changed", "year_month": "2026-09"}).status_code == 409
    assert api.post("/api/puzzles/1/replace", files={"file": ("new.png", png(), "image/png")}).status_code == 409


def test_unconfigured_asset_and_future_month_can_be_deleted(tmp_path: Path) -> None:
    api = client(tmp_path)
    loose_asset = api.post("/api/puzzle-assets", files={"file": ("loose.png", png(), "image/png")}).json()["id"]
    configured_asset = api.post("/api/puzzle-assets", files={"file": ("future.png", png(), "image/png")}).json()["id"]
    api.post("/api/puzzles/configure", json={"asset_id": configured_asset, "year_month": "2026-12", "name": "Future", "x": 50, "y": 0, "size": 500})

    assert api.delete(f"/api/puzzle-assets/{loose_asset}").status_code == 200
    assert api.delete("/api/puzzles/1").status_code == 200
    assert api.get("/api/puzzle-assets").json()["items"] == []
    assert api.get("/api/puzzles").json()["items"] == []


def test_current_and_historical_months_cannot_be_deleted(tmp_path: Path) -> None:
    api = client(tmp_path)
    for month in ("2026-09", "2026-10"):
        asset_id = api.post("/api/puzzle-assets", files={"file": (f"{month}.png", png(), "image/png")}).json()["id"]
        api.post("/api/puzzles/configure", json={"asset_id": asset_id, "year_month": month, "name": month, "x": 50, "y": 0, "size": 500})

    assert api.delete("/api/puzzles/1").status_code == 409
    assert api.delete("/api/puzzles/2").status_code == 409


def test_future_month_can_be_unpublished_and_republished_but_current_month_cannot(tmp_path: Path) -> None:
    api = client(tmp_path)
    version_ids = []
    for month in ("2026-10", "2026-12"):
        asset_id = api.post("/api/puzzle-assets", files={"file": (f"{month}.png", png(), "image/png")}).json()["id"]
        version = api.post("/api/puzzles/configure", json={"asset_id": asset_id, "year_month": month, "name": month, "x": 50, "y": 0, "size": 500}).json()
        version_ids.append(version["id"])
        api.post(f"/api/puzzles/versions/{version['id']}/publish")

    assert api.post("/api/puzzles/1/deactivate").status_code == 409
    unpublished = api.post("/api/puzzles/2/deactivate")
    republished = api.post(f"/api/puzzles/versions/{version_ids[1]}/publish")
    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "withdrawn"
    assert republished.json()["status"] == "published"


def test_month_rules_do_not_require_system_timezone_database(tmp_path: Path, monkeypatch) -> None:
    api = client(tmp_path)
    del api.app.state.puzzle_current_month
    monkeypatch.setattr(
        puzzles_api,
        "ZoneInfo",
        lambda _name: (_ for _ in ()).throw(RuntimeError("timezone database unavailable")),
        raising=False,
    )
    asset_id = api.post("/api/puzzle-assets", files={"file": ("future.png", png(), "image/png")}).json()["id"]
    api.post("/api/puzzles/configure", json={"asset_id": asset_id, "year_month": "2099-12", "name": "Future", "x": 50, "y": 0, "size": 500})

    edited = api.patch("/api/puzzles/1", json={"year_month": "2099-12", "name": "Still Future"})
    assert edited.status_code == 200
