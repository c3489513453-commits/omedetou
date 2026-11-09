from __future__ import annotations

import copy
import json
from pathlib import Path
import pytest

from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.audio_assets import DEFAULT_AUDIO_PRESET, sync_published_audio_assets
from omedetou_admin.config import Settings
from omedetou_admin.models import AudioAssetStatus, Card, WorkflowStatus
from learning_auth import authenticate


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


def seed_card_and_audio(app, *, publish_example: bool = True):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload = document["cards"][0]
    with app.state.session_factory() as session:
        card = Card(id=payload["id"], workflow_status=WorkflowStatus.PUBLISHED,
                    original_payload=copy.deepcopy(payload), draft_payload=copy.deepcopy(payload),
                    published_payload=copy.deepcopy(payload), version_number=1)
        session.add(card); session.flush()
        assets = sync_published_audio_assets(session, card, DEFAULT_AUDIO_PRESET)
        for asset in assets:
            if asset.kind == "title" or publish_example:
                asset.status = AudioAssetStatus.PUBLISHED
                asset.mp3_relative_path = f"public/aa/{asset.id}.mp3"
                asset.sha256 = str(asset.id) * 64
                asset.size_bytes = 123
        session.commit()
        return payload["id"], [(asset.id, asset.kind, asset.usage_index) for asset in assets]


def test_learning_api_projects_only_published_title_and_usage_audio(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        card_id, assets = seed_card_and_audio(app)

        response = client.get("/api/learning/cards")

        assert response.status_code == 200
        card = response.json()["cards"][0]
        title_id = next(asset_id for asset_id, kind, _ in assets if kind == "title")
        assert card["audio"]["title"] == {"url": f"/api/audio/public/{title_id}", "sha256": str(title_id) * 64, "mime_type": "audio/mpeg"}
        for usage_index, usage in enumerate(card["content"]["usages"]):
            example_id = next((asset_id for asset_id, kind, index in assets if kind == "example" and index == usage_index), None)
            if example_id is None:
                assert "audio" not in usage["example"]
            else:
                assert usage["example"]["audio"]["url"] == f"/api/audio/public/{example_id}"
        with app.state.session_factory() as session:
            stored = session.get(Card, card_id)
            assert "audio" not in stored.published_payload


def test_learning_api_omits_missing_or_stale_audio_without_dropping_card(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        _card_id, assets = seed_card_and_audio(app, publish_example=False)
        with app.state.session_factory() as session:
            title_id = next(asset_id for asset_id, kind, _ in assets if kind == "title")
            from omedetou_admin.models import AudioAsset
            session.get(AudioAsset, title_id).status = AudioAssetStatus.STALE
            session.commit()

        card = client.get("/api/learning/cards").json()["cards"][0]

        assert "audio" not in card
        assert all("audio" not in usage["example"] for usage in card["content"]["usages"])


@pytest.mark.parametrize("state,code", [(None, "unauthenticated"), ("pending_verification", "email_not_verified"), ("disabled", "account_disabled"), ("pending_deletion", "account_pending_deletion")])
def test_all_learning_reads_require_active_verified_account(runtime_root, state, code):
    from omedetou_admin.models import LearningUser
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        if state is not None:
            authenticate(client)
            with app.state.session_factory.begin() as db:
                db.get(LearningUser, "learner-a").status = state
        for path in ["/api/learning/cards", "/api/learning/connection-exercises", "/api/learning/puzzles/current", "/api/learning/puzzles/months", "/api/learning/puzzles/2026-10", "/api/learning/puzzle-assets/versions/1/master.webp", "/api/audio/public/1"]:
            response = client.get(path)
            assert response.status_code == (401 if state is None else 403), path
            assert response.json()["code"] == code
