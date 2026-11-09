from __future__ import annotations

import io
import json
import wave
from pathlib import Path

from fastapi.testclient import TestClient
from learning_auth import authenticate
from sqlalchemy import select

from omedetou_admin.app import create_app
from omedetou_admin.audio_jobs import AudioJobService
from omedetou_admin.audio_storage import AudioStorage
from omedetou_admin.card_service import CardService
from omedetou_admin.config import Settings
from omedetou_admin.models import AudioAsset, AudioAssetStatus, AudioJobStatus, Card
from omedetou_admin.tts_engine import RetryableTtsError


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


def wav_bytes() -> bytes:
    target = io.BytesIO()
    with wave.open(target, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(24000)
        output.writeframes(b"\x01\x00" * 240)
    return target.getvalue()


class SelectiveEngine:
    def __init__(self, rejected_text: str | None = None):
        self.rejected_text = rejected_text

    def synthesize(self, text, style_id, speed, pitch):
        if text == self.rejected_text:
            raise RetryableTtsError("temporary engine failure")
        return wav_bytes()


def copy_transcoder(source: Path, target: Path) -> None:
    target.write_bytes(b"ID3" + source.read_bytes())


def test_published_card_audio_generation_retry_review_and_learning_delivery(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    storage = AudioStorage(runtime_root / "audio", copy_transcoder)
    app.state.audio_storage = storage
    with app.state.session_factory() as session:
        from test_grammar_workflow import scoped_ready
        book,card,candidate,assets=scoped_ready(session)
        card_id=card.id;book_id=book.id;card_version=card.version_number
        for asset in assets:
            asset.status=AudioAssetStatus.PENDING;asset.mp3_relative_path=None;asset.wav_relative_path=None
        session.commit()
        assert assets and all(asset.status == AudioAssetStatus.PENDING for asset in assets)

        failed_asset = assets[-1]
        first = AudioJobService(session, SelectiveEngine(failed_asset.adapted_text), storage)
        first_job = first.create_job([asset.id for asset in assets], scope="batch")
        first.run(first_job.id)
        session.refresh(first_job)
        assert first_job.status == AudioJobStatus.PARTIAL
        assert failed_asset.status == AudioAssetStatus.FAILED

        retry = AudioJobService(session, SelectiveEngine(), storage)
        retry_job = retry.create_job([failed_asset.id], scope="asset")
        retry.run(retry_job.id)
        session.refresh(failed_asset)
        assert failed_asset.status == AudioAssetStatus.GENERATED
        asset_versions = [(asset.id, asset.version_number) for asset in assets]

    with TestClient(app) as client:
        authenticate(client)
        for asset_id, version in asset_versions:
            approved = client.post(f"/api/audio/assets/{asset_id}/approve", json={"expected_version": version})
            assert approved.status_code == 200
            published = client.post(
                f"/api/audio/assets/{asset_id}/publish",
                json={"expected_version": approved.json()["version_number"]},
            )
            assert published.status_code == 200

        before = client.get('/api/learning/cards').json()['cards'][0]
        assert 'audio' not in before
        release=client.post(f'/api/textbooks/{book_id}/cards/{card_id}/workflow-action',json={'action':'publish_grammar','expected_version':card_version})
        assert release.status_code==200,release.text
        learning = client.get("/api/learning/cards")
        assert learning.status_code == 200
        projected = learning.json()["cards"][0]
        urls = [projected["audio"]["title"]["url"]]
        urls.extend(
            usage["example"]["audio"]["url"]
            for usage in projected["content"]["usages"]
            if "audio" in usage["example"]
        )
        assert len(urls) == len(assets)
        for url in urls:
            media = client.get(url)
            assert media.status_code == 200
            assert media.content.startswith(b"ID3")
