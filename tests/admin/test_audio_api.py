from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from learning_auth import authenticate

from omedetou_admin.app import create_app
from omedetou_admin.audio_assets import AudioPreset, DEFAULT_AUDIO_PRESET, sync_published_audio_assets
from omedetou_admin.config import Settings
from omedetou_admin.models import AudioAsset, AudioAssetStatus, Card, WorkflowStatus
from tests.admin.test_audio_assets import add_published_card
import pytest


def prepared_asset(app, *, status=AudioAssetStatus.PENDING):
    with app.state.session_factory() as session:
        card = add_published_card(session)
        asset = sync_published_audio_assets(session, card, DEFAULT_AUDIO_PRESET)[0]
        asset.status = status
        session.commit()
        return asset.id, asset.version_number


@pytest.mark.parametrize('status',[AudioAssetStatus.QUEUED,AudioAssetStatus.GENERATING])
def test_active_audio_cannot_be_overridden_deleted_or_regenerated(runtime_root,status):
    app=create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        asset_id,version=prepared_asset(app,status=status)
        assert client.put(f'/api/audio/assets/{asset_id}/override',json={'text':'编辑','expected_version':version}).status_code==409
        assert client.delete('/api/audio/cards/card_audio_test').status_code==409
        assert client.post('/api/audio/cards/card_audio_test/regenerate',json={'style_id':1937616896}).status_code==409
        with app.state.session_factory() as db:
            assert db.get(AudioAsset,asset_id).status==status


def test_audio_generation_rejects_pending_card_draft_before_using_old_payload(runtime_root):
    import copy
    app=create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        asset_id,_=prepared_asset(app)
        with app.state.session_factory() as db:
            card=db.get(Card,'card_audio_test')
            draft=copy.deepcopy(card.draft_payload);draft['content']['reading']='みかくにんのへんこう'
            card.draft_payload=draft;db.commit()
        for response in (
            client.post('/api/audio/jobs',json={'scope':'asset','asset_ids':[asset_id]}),
            client.post('/api/audio/cards/card_audio_test/regenerate',json={'style_id':1937616896}),
        ):
            assert response.status_code==409
            assert '审核' in response.json()['detail']


def test_audio_assets_list_and_create_job(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        app.state.audio_job_runner.enqueue = lambda _job_id: None
        asset_id, _ = prepared_asset(app)

        listing = client.get("/api/audio/assets", params={"status": "pending"})
        created = client.post("/api/audio/jobs", json={"scope": "asset", "asset_ids": [asset_id]})

        assert listing.status_code == 200
        title = next(item for item in listing.json()["items"] if item["kind"] == "title")
        assert title["source_text"] == "～（よ）うが／～（よ）うと"
        assert title["grammar"] == "～（よ）うが／～（よ）うと"
        assert title["source"]["document_type"] == "ordinary_pdf"
        assert "level" in title["source"]
        assert listing.json()["status_counts"]["pending"] == 1
        assert created.status_code == 202
        assert created.json()["requested_count"] == 1


def test_pending_audio_group_excludes_obsolete_assets(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        prepared_asset(app, status=AudioAssetStatus.STALE)
        with app.state.session_factory() as session:
            for asset in session.query(AudioAsset).filter(AudioAsset.card_id == "card_audio_test"):
                asset.status = AudioAssetStatus.STALE
            session.commit()
        pending_group = client.get("/api/audio/assets", params={"status": "pending"}).json()
        active_group = client.get("/api/audio/assets", params={"status": "generating"}).json()

    assert pending_group["total"] == 0
    assert pending_group["status_counts"]["pending"] == 0
    assert active_group["total"] == 0


def test_audio_listing_excludes_assets_whose_card_is_not_currently_published(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        prepared_asset(app)
        with app.state.session_factory() as session:
            session.get(Card, "card_audio_test").workflow_status = WorkflowStatus.ARCHIVED
            session.commit()

        listing = client.get("/api/audio/assets").json()

    assert listing["total"] == 0
    assert listing["status_counts"]["pending"] == 0


def test_duplicate_job_request_only_enqueues_the_reused_job_once(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        enqueued = []
        app.state.audio_job_runner.enqueue = enqueued.append
        asset_id, _ = prepared_asset(app)

        first = client.post("/api/audio/jobs", json={"scope": "asset", "asset_ids": [asset_id]})
        second = client.post("/api/audio/jobs", json={"scope": "asset", "asset_ids": [asset_id]})

        assert first.status_code == second.status_code == 202
        assert first.json()["id"] == second.json()["id"]
        assert enqueued == [first.json()["id"]]


def test_audio_health_reports_missing_engine_without_failing_the_admin_page(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    app.state.tts_engine = type("OfflineEngine", (), {"health": lambda self: False})()
    with TestClient(app) as client:
        response = client.get("/api/audio/health")

    assert response.status_code == 200
    assert response.json()["available"] is False
    assert "未启动" in response.json()["message"]


def test_audio_voices_expose_only_reviewed_choices(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    app.state.tts_engine = type("VoiceEngine", (), {"voices": lambda self: [
        {"style_id": 1937616896, "voice_name": "にせ / ノーマル", "model_uuid": "model-nise"},
        {"style_id": 606865152, "voice_name": "fumifumi / ノーマル", "model_uuid": "model-fumifumi"},
        {"style_id": 1628969216, "voice_name": "TANAKA / ノーマル", "model_uuid": "model-tanaka"},
        {"style_id": 1310138976, "voice_name": "阿井田 茂 / ノーマル", "model_uuid": "model-aida"},
    ]})()
    with TestClient(app) as client:
        response = client.get("/api/audio/voices")

    assert response.status_code == 200
    assert response.json() == {"items": [
        {"style_id": 1937616896, "voice_name": "にせ / ノーマル", "model_uuid": "model-nise"},
        {"style_id": 606865152, "voice_name": "fumifumi / ノーマル", "model_uuid": "model-fumifumi"},
        {"style_id": 1628969216, "voice_name": "TANAKA / ノーマル", "model_uuid": "model-tanaka"},
    ]}


def test_switching_voice_deletes_unpublished_versions_and_enqueues_the_whole_card(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    enqueued = []
    app.state.audio_job_runner.enqueue = enqueued.append
    app.state.tts_engine = type("VoiceEngine", (), {"voices": lambda self: [
        {"style_id": 1937616896, "voice_name": "にせ / ノーマル", "model_uuid": "model-nise"},
    ]})()
    with TestClient(app) as client:
        with app.state.session_factory() as session:
            card = add_published_card(session)
            old_preset = AudioPreset(model_uuid="model-old", voice_name="旧声音", style_id=7, preset_version="old-v1")
            old_assets = sync_published_audio_assets(session, card, old_preset)
            old_id = old_assets[0].id
            for asset in old_assets:
                asset.status = AudioAssetStatus.GENERATED
                relative = f"public/old/{asset.id}.mp3"
                path = app.state.audio_storage.resolve_public(relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"old")
                asset.mp3_relative_path = relative
            session.commit()
        response = client.post("/api/audio/cards/card_audio_test/regenerate", json={"style_id": 1937616896})

    assert response.status_code == 202
    assert response.json()["requested_count"] == 3
    assert enqueued == [response.json()["id"]]
    with app.state.session_factory() as session:
        old = session.get(AudioAsset, old_id)
        replacements = list(session.query(AudioAsset).filter(
            AudioAsset.card_id == "card_audio_test",
            AudioAsset.style_id == 1937616896,
        ))
        assert old is None
        assert not app.state.audio_storage.resolve_public(f"public/old/{old_id}.mp3").exists()
        assert len(replacements) == 3
        assert {item.voice_name for item in replacements} == {"にせ / ノーマル"}


def test_card_review_and_publish_are_atomic(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        prepared_asset(app, status=AudioAssetStatus.GENERATED)
        with app.state.session_factory() as session:
            assets = list(session.query(AudioAsset).filter(AudioAsset.card_id == "card_audio_test"))
            for asset in assets:
                relative = f"public/card/{asset.id}.mp3"
                path = app.state.audio_storage.resolve_public(relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"ID3-card")
                asset.mp3_relative_path = relative
                asset.sha256 = str(asset.id) * 64
                asset.size_bytes = path.stat().st_size
                asset.status = AudioAssetStatus.GENERATED
            session.commit()

        approved = client.post("/api/audio/cards/card_audio_test/approve")
        published = client.post("/api/audio/cards/card_audio_test/publish")

    assert approved.status_code == 200
    assert {item["status"] for item in approved.json()["items"]} == {"approved"}
    assert published.status_code == 200
    assert {item["status"] for item in published.json()["items"]} == {"published"}


def test_published_card_audio_can_return_to_approved(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        prepared_asset(app, status=AudioAssetStatus.GENERATED)
        with app.state.session_factory() as session:
            assets = list(session.query(AudioAsset).filter(AudioAsset.card_id == "card_audio_test"))
            for asset in assets:
                relative = f"public/card/{asset.id}.mp3"
                path = app.state.audio_storage.resolve_public(relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"ID3-card")
                asset.mp3_relative_path = relative
                asset.status = AudioAssetStatus.APPROVED
            session.commit()
        assert client.post("/api/audio/cards/card_audio_test/publish").status_code == 200

        staged = client.post("/api/audio/cards/card_audio_test/unpublish")

    assert staged.status_code == 200
    assert {item["status"] for item in staged.json()["items"]} == {"approved"}
    assert all(item["published_at"] is None for item in staged.json()["items"])


def test_deleting_card_audio_keeps_the_knowledge_card(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        prepared_asset(app, status=AudioAssetStatus.PUBLISHED)

        deleted = client.delete("/api/audio/cards/card_audio_test")

    assert deleted.status_code == 200
    assert deleted.json()["deleted"] >= 1
    with app.state.session_factory() as session:
        assert session.get(Card, "card_audio_test") is not None
        remaining = list(session.query(AudioAsset).filter(AudioAsset.card_id == "card_audio_test"))
        assert remaining
        assert {item.status for item in remaining} == {AudioAssetStatus.STALE,AudioAssetStatus.ARCHIVED}
        assert all(item.mp3_relative_path is None for item in remaining)


def test_card_review_refuses_partial_state_without_changing_any_asset(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        prepared_asset(app, status=AudioAssetStatus.GENERATED)
        with app.state.session_factory() as session:
            assets = list(session.query(AudioAsset).filter(AudioAsset.card_id == "card_audio_test").order_by(AudioAsset.id))
            assets[-1].status = AudioAssetStatus.FAILED
            session.commit()

        response = client.post("/api/audio/cards/card_audio_test/approve")

    assert response.status_code == 409
    with app.state.session_factory() as session:
        states = [item.status for item in session.query(AudioAsset).filter(AudioAsset.card_id == "card_audio_test")]
        assert AudioAssetStatus.APPROVED not in states


def test_audio_review_publish_prepares_asset_without_exposing_partial_release(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        asset_id, version = prepared_asset(app, status=AudioAssetStatus.GENERATED)
        relative = f"public/aa/{asset_id}.mp3"
        path = app.state.audio_storage.resolve_public(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"ID3-published")
        with app.state.session_factory() as session:
            asset = session.get(__import__("omedetou_admin.models", fromlist=["AudioAsset"]).AudioAsset, asset_id)
            asset.mp3_relative_path = relative
            asset.sha256 = "a" * 64
            asset.size_bytes = path.stat().st_size
            session.commit()

        assert client.get(f"/api/audio/public/{asset_id}").status_code == 404
        approved = client.post(f"/api/audio/assets/{asset_id}/approve", json={"expected_version": version})
        published = client.post(f"/api/audio/assets/{asset_id}/publish", json={"expected_version": approved.json()["version_number"]})
        media = client.get(f"/api/audio/public/{asset_id}")

        assert published.status_code == 200
        assert published.json()["status"] == "published"
        assert media.status_code == 404
        preview=client.get(f'/api/audio/assets/{asset_id}/preview')
        assert preview.status_code == 200 and preview.content == b'ID3-published'
        assert preview.headers["content-type"].startswith("audio/mpeg")


def test_audio_state_transition_and_version_conflicts_are_explicit(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        asset_id, version = prepared_asset(app)

        wrong_state = client.post(f"/api/audio/assets/{asset_id}/approve", json={"expected_version": version})
        stale_version = client.put(
            f"/api/audio/assets/{asset_id}/override",
            json={"expected_version": version + 1, "text": "ようが、ようと"},
        )

        assert wrong_state.status_code == 409
        assert stale_version.status_code == 409


def test_override_replaces_the_old_unpublished_audio(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        asset_id, version = prepared_asset(app, status=AudioAssetStatus.GENERATED)

        response = client.put(
            f"/api/audio/assets/{asset_id}/override",
            json={"expected_version": version, "text": "ようが、ようと"},
        )

        assert response.status_code == 200
        assert response.json()["id"] != asset_id
        assert response.json()["effective_text"] == "ようが、ようと"
        assert response.json()["status"] == "pending"
        with app.state.session_factory() as session:
            assert session.get(AudioAsset, asset_id) is None


def test_publishing_replacement_retains_the_previous_live_audio(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        old_id, _old_version = prepared_asset(app, status=AudioAssetStatus.PUBLISHED)
        with app.state.session_factory() as session:
            old = session.get(AudioAsset, old_id)
            old.mp3_relative_path = f"public/old/{old_id}.mp3"
            path = app.state.audio_storage.resolve_public(old.mp3_relative_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"ID3-old")
            replacement = AudioAsset(
                card_id=old.card_id, usage_index=old.usage_index, slot_key=old.slot_key, kind=old.kind,
                source_text=old.source_text, adapted_text=old.adapted_text,
                input_fingerprint="b" * 64, engine=old.engine, engine_version=old.engine_version,
                model_uuid="new-model", voice_name="new voice", style_id=8,
                preset_version="new-v1", speed=old.speed, pitch=old.pitch,
                status=AudioAssetStatus.APPROVED, mp3_relative_path="public/new.mp3",
                sha256="b" * 64, size_bytes=3,
            )
            new_path = app.state.audio_storage.resolve_public("public/new.mp3")
            new_path.parent.mkdir(parents=True, exist_ok=True)
            new_path.write_bytes(b"new")
            session.add(replacement)
            session.commit()
            replacement_id = replacement.id

        response = client.post(
            f"/api/audio/assets/{replacement_id}/publish",
            json={"expected_version": 1},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "published"
        with app.state.session_factory() as session:
            assert session.get(AudioAsset, old_id).status == AudioAssetStatus.ARCHIVED
            assert session.get(AudioAsset, replacement_id).status == AudioAssetStatus.PUBLISHED
        assert path.exists()


def test_public_delivery_rejects_corrupt_relative_path(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        asset_id, _ = prepared_asset(app, status=AudioAssetStatus.PUBLISHED)
        with app.state.session_factory() as session:
            model = __import__("omedetou_admin.models", fromlist=["AudioAsset"]).AudioAsset
            asset = session.get(model, asset_id)
            asset.mp3_relative_path = "../secret.mp3"
            session.commit()

        response = client.get(f"/api/audio/public/{asset_id}")

        assert response.status_code == 404


def test_audio_card_statuses_are_exclusive_and_filters_return_complete_cards(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        with app.state.session_factory() as db:
            card=add_published_card(db)
            assets=sync_published_audio_assets(db,card,DEFAULT_AUDIO_PRESET)
            for asset in assets:asset.status=AudioAssetStatus.PUBLISHED
            assets[0].status=AudioAssetStatus.PENDING
            db.commit();count=len(assets)
        result=client.get('/api/audio/assets').json()
        assert result['status_counts']['all']==1
        assert result['status_counts']['pending']==1
        assert result['status_counts']['published']==0
        assert sum(value for key,value in result['status_counts'].items() if key!='all')==1
        pending=client.get('/api/audio/assets?status=pending').json()
        assert len(pending['items'])==count
        assert pending['card_total']==1
        missing=client.get('/api/audio/assets?q=not-existing-text').json()
        assert missing['status_counts']['all']==0 and not missing['items']


def test_same_voice_regeneration_creates_new_assets_after_previous_publish(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    app.state.audio_job_runner.enqueue=lambda ident:None
    app.state.tts_engine=type("VoiceEngine",(),{"voices":lambda self:[
        {"style_id":1937616896,"voice_name":"test","model_uuid":"test-model"}
    ]})()
    with TestClient(app) as client:
        with app.state.session_factory() as db:add_published_card(db)
        first=client.post('/api/audio/cards/card_audio_test/regenerate',json={"style_id":1937616896})
        assert first.status_code==202,first.text
        from omedetou_admin.models import AudioJob,AudioJobStatus
        with app.state.session_factory() as db:
            job=db.get(AudioJob,first.json()['id']);job.status=AudioJobStatus.COMPLETED
            assets=list(db.query(AudioAsset).filter(AudioAsset.card_id=='card_audio_test'))
            previous={asset.id for asset in assets}
            for asset in assets:asset.status=AudioAssetStatus.PUBLISHED
            db.commit()
        second=client.post('/api/audio/cards/card_audio_test/regenerate',json={"style_id":1937616896})
        assert second.status_code==202,second.text
        with app.state.session_factory() as db:
            assets=list(db.query(AudioAsset).filter(AudioAsset.card_id=='card_audio_test'))
            assert previous.issubset({asset.id for asset in assets})
            assert len([asset for asset in assets if asset.id not in previous])==3
