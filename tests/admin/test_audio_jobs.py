from __future__ import annotations

import io
import hashlib
import wave
from pathlib import Path

import pytest
from sqlalchemy import select

from omedetou_admin.audio_assets import DEFAULT_AUDIO_PRESET, sync_published_audio_assets
from omedetou_admin.audio_jobs import AudioJobService, NonRetryableAudioError
from omedetou_admin.audio_storage import AudioStorage
from omedetou_admin.models import (
    AudioAssetStatus,
    AudioJob,
    AudioJobItem,
    AudioJobItemStatus,
    AudioJobStatus,
)
from tests.admin.test_audio_assets import add_published_card


def wav_bytes() -> bytes:
    target = io.BytesIO()
    with wave.open(target, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(24000)
        output.writeframes(b"\x01\x00" * 240)
    return target.getvalue()


class FakeEngine:
    def __init__(self, failures: int = 0):
        self.failures = failures
        self.calls = 0

    def synthesize(self, text, style_id, speed, pitch):
        self.calls += 1
        if self.calls <= self.failures:
            from omedetou_admin.tts_engine import RetryableTtsError
            raise RetryableTtsError("temporary")
        return wav_bytes()


def test_worker_isolates_unexpected_failure_and_processes_next_job(db_session,tmp_path,monkeypatch):
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.orm.exc import StaleDataError
    from omedetou_admin.audio_jobs import AudioJobRunner
    from omedetou_admin.models import AudioAsset
    factory=sessionmaker(bind=db_session.get_bind())
    card=add_published_card(db_session)
    assets=sync_published_audio_assets(db_session,card,DEFAULT_AUDIO_PRESET);db_session.commit()
    storage=AudioStorage(tmp_path/'worker-audio',copy_transcoder)
    service=AudioJobService(db_session,FakeEngine(),storage)
    bad=service.create_job([assets[0].id],scope='asset').id
    good=service.create_job([assets[1].id],scope='asset').id
    original=AudioJobService.run
    def broken_once(self,job_id):
        if job_id==bad:
            job=self.session.get(AudioJob,job_id);job.status=AudioJobStatus.RUNNING;self.session.commit()
            raise StaleDataError('concurrent edit')
        return original(self,job_id)
    monkeypatch.setattr(AudioJobService,'run',broken_once)
    runner=AudioJobRunner(factory,FakeEngine(),storage)
    runner.enqueue(bad);runner.enqueue(good);runner.queue.put(None)
    runner._work()
    with factory() as db:
        assert db.get(AudioJob,bad).status==AudioJobStatus.FAILED
        assert 'concurrent edit' in db.get(AudioJob,bad).error_summary
        assert db.get(AudioJob,good).status==AudioJobStatus.COMPLETED
        assert db.get(AudioAsset,assets[0].id).status==AudioAssetStatus.FAILED
        assert db.get(AudioAsset,assets[1].id).status==AudioAssetStatus.GENERATED
        failed=db.scalar(select(AudioJobItem).where(AudioJobItem.job_id==bad))
        assert failed.status==AudioJobItemStatus.FAILED
        retry=AudioJobService(db,FakeEngine(),storage).create_job([failed.asset_id],scope='asset')
        assert retry.status==AudioJobStatus.QUEUED


def copy_transcoder(source: Path, target: Path) -> None:
    target.write_bytes(b"ID3" + source.read_bytes())


def test_storage_rejects_invalid_wav_and_paths_outside_root(tmp_path: Path) -> None:
    storage = AudioStorage(tmp_path / "audio", copy_transcoder)

    with pytest.raises(NonRetryableAudioError, match="WAV"):
        storage.store(1, "a" * 64, b"not-wave")
    with pytest.raises(ValueError, match="relative"):
        storage.resolve_public("../escape.mp3")


def test_storage_hash_describes_the_served_mp3(tmp_path: Path) -> None:
    storage = AudioStorage(tmp_path / "audio", copy_transcoder)

    stored = storage.store(1, "a" * 64, wav_bytes())

    mp3 = (tmp_path / "audio" / stored.mp3_relative_path).read_bytes()
    assert stored.sha256 == hashlib.sha256(mp3).hexdigest()


def test_job_retries_twice_then_completes_and_stores_mp3(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    asset = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)[0]
    db_session.commit()
    engine = FakeEngine(failures=2)
    service = AudioJobService(db_session, engine, AudioStorage(tmp_path / "audio", copy_transcoder))

    job = service.create_job([asset.id], scope="asset")
    service.run(job.id)

    db_session.refresh(job)
    db_session.refresh(asset)
    item = db_session.scalar(select(AudioJobItem).where(AudioJobItem.job_id == job.id))
    assert engine.calls == 3
    assert job.status == AudioJobStatus.COMPLETED
    assert item.status == AudioJobItemStatus.COMPLETED
    assert item.attempts == 3
    assert asset.status == AudioAssetStatus.GENERATED
    assert (tmp_path / "audio" / asset.mp3_relative_path).read_bytes().startswith(b"ID3")


def test_duplicate_queued_request_reuses_open_job_item(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    asset = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)[0]
    db_session.commit()
    service = AudioJobService(db_session, FakeEngine(), AudioStorage(tmp_path / "audio", copy_transcoder))

    first = service.create_job([asset.id], scope="asset")
    second = service.create_job([asset.id], scope="asset")

    assert second.id == first.id
    assert second._audio_reused is True
    assert len(db_session.scalars(select(AudioJob)).all()) == 1


def test_mixed_batch_does_not_silently_drop_assets_already_in_an_open_job(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    assets = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()
    service = AudioJobService(db_session, FakeEngine(), AudioStorage(tmp_path / "audio", copy_transcoder))
    service.create_job([assets[0].id], scope="asset")

    with pytest.raises(ValueError, match="已有生成任务"):
        service.create_job([assets[0].id, assets[1].id], scope="batch")

    assert assets[1].status == AudioAssetStatus.PENDING


def test_recovery_marks_interrupted_items_failed(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    asset = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)[0]
    db_session.commit()
    service = AudioJobService(db_session, FakeEngine(), AudioStorage(tmp_path / "audio", copy_transcoder))
    job = service.create_job([asset.id], scope="asset")
    job.status = AudioJobStatus.RUNNING
    item = db_session.scalar(select(AudioJobItem).where(AudioJobItem.job_id == job.id))
    item.status = AudioJobItemStatus.GENERATING
    asset.status = AudioAssetStatus.GENERATING
    db_session.commit()

    service.recover_interrupted()

    db_session.refresh(job)
    db_session.refresh(item)
    assert job.status == AudioJobStatus.FAILED
    assert item.status == AudioJobItemStatus.FAILED
    assert "中断" in item.error_summary


def test_pre_cancelled_job_restores_unstarted_assets_for_retry(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    assets = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()
    engine = FakeEngine()
    service = AudioJobService(db_session, engine, AudioStorage(tmp_path / "audio", copy_transcoder))
    job = service.create_job([asset.id for asset in assets], scope="batch")
    service.cancel_job(job.id)

    service.run(job.id)

    assert engine.calls == 0
    assert job.status == AudioJobStatus.CANCELLED
    assert all(asset.status == AudioAssetStatus.PENDING for asset in assets)


def test_recovery_marks_queued_jobs_and_assets_retryable(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    asset = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)[0]
    db_session.commit()
    service = AudioJobService(db_session, FakeEngine(), AudioStorage(tmp_path / "audio", copy_transcoder))
    job = service.create_job([asset.id], scope="asset")

    service.recover_interrupted()

    db_session.refresh(job)
    db_session.refresh(asset)
    assert job.status == AudioJobStatus.FAILED
    assert asset.status == AudioAssetStatus.FAILED


def test_regenerating_reviewed_output_replaces_the_old_asset(db_session, tmp_path: Path) -> None:
    card = add_published_card(db_session)
    original = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)[0]
    original.status = AudioAssetStatus.FAILED
    original.wav_relative_path = "source/old.wav"
    original.mp3_relative_path = "public/old.mp3"
    original.sha256 = "a" * 64
    db_session.commit()
    original_id = original.id
    service = AudioJobService(db_session, FakeEngine(), AudioStorage(tmp_path / "audio", copy_transcoder))

    job = service.create_job([original_id], scope="asset")
    item = db_session.scalar(select(AudioJobItem).where(AudioJobItem.job_id == job.id))

    assert item.asset_id != original_id
    assert db_session.get(type(original), original_id) is None
    replacement = db_session.get(type(original), item.asset_id)
    assert replacement.status == AudioAssetStatus.QUEUED
    assert replacement.mp3_relative_path is None
