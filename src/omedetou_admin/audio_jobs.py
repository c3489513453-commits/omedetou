from __future__ import annotations

import queue
import threading
import hashlib
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .audio_storage import AudioStorage, NonRetryableAudioError
from .audio_assets import delete_audio_asset,ensure_reviewed_audio_source,ensure_current_audio_input
from .models import AudioAsset, AudioAssetStatus, AudioJob, AudioJobItem, AudioJobItemStatus, AudioJobStatus,Card
from .tts_engine import RetryableTtsError


def _now():
    return datetime.now(timezone.utc)


class AudioJobService:
    def __init__(self, session: Session, engine, storage: AudioStorage):
        self.session = session
        self.engine = engine
        self.storage = storage

    def create_job(self, asset_ids: list[int], *, scope: str, import_batch_id: int | None = None) -> AudioJob:
        unique_ids = list(dict.fromkeys(asset_ids))
        if not unique_ids:
            raise ValueError("没有可生成的音频资产")
        assets = list(self.session.scalars(select(AudioAsset).where(AudioAsset.id.in_(unique_ids))))
        if len(assets) != len(unique_ids):
            raise KeyError("音频资产不存在")
        for asset in assets:
            ensure_reviewed_audio_source(self.session.get(Card,asset.card_id))
        if scope != 'private-auto':
            from .grammar_release import ensure_release
            for card_id in {asset.card_id for asset in assets}:
                ensure_release(self.session,self.session.get(Card,card_id)).auto_release=False
        open_items = list(self.session.scalars(
            select(AudioJobItem)
            .join(AudioJob, AudioJob.id == AudioJobItem.job_id)
            .where(AudioJobItem.asset_id.in_(unique_ids), AudioJob.status.in_([AudioJobStatus.QUEUED, AudioJobStatus.RUNNING]))
        ))
        if open_items:
            open_asset_ids = {item.asset_id for item in open_items}
            if open_asset_ids == set(unique_ids) and len({item.job_id for item in open_items}) == 1:
                job = self.session.get(AudioJob, open_items[0].job_id)
                self.session.commit()
                job._audio_reused = True
                return job
            raise ValueError("部分音频已有生成任务，请等待完成后重试")
        generation_assets = []
        for asset in assets:
            if asset.status not in {AudioAssetStatus.PENDING, AudioAssetStatus.FAILED, AudioAssetStatus.STALE}:
                raise ValueError(f"音频资产 {asset.id} 当前状态不允许生成")
            if asset.wav_relative_path or asset.mp3_relative_path:
                fingerprint = hashlib.sha256(
                    f"{asset.input_fingerprint}\0regenerate\0{asset.version_number}".encode()
                ).hexdigest()
                replacement = AudioAsset(
                    card_id=asset.card_id, usage_index=asset.usage_index, slot_key=asset.slot_key,
                    kind=asset.kind, source_text=asset.source_text, adapted_text=asset.adapted_text,
                    synthesis_text_override=asset.synthesis_text_override, input_fingerprint=fingerprint,
                    engine=asset.engine, engine_version=asset.engine_version, model_uuid=asset.model_uuid,
                    voice_name=asset.voice_name, style_id=asset.style_id, preset_version=asset.preset_version,
                    speed=asset.speed, pitch=asset.pitch, status=AudioAssetStatus.PENDING,
                )
                self.session.add(replacement)
                self.session.flush()
                delete_audio_asset(self.session, self.storage, asset)
                asset = replacement
            generation_assets.append(asset)
        job = AudioJob(scope=scope, import_batch_id=import_batch_id, status=AudioJobStatus.QUEUED, requested_count=len(generation_assets))
        self.session.add(job)
        self.session.flush()
        for asset in generation_assets:
            asset.status = AudioAssetStatus.QUEUED
            self.session.add(AudioJobItem(job_id=job.id, asset_id=asset.id, status=AudioJobItemStatus.QUEUED))
        self.session.commit()
        job._audio_reused = False
        return job

    def run(self, job_id: int) -> None:
        job = self.session.get(AudioJob, job_id)
        if job is None or job.status != AudioJobStatus.QUEUED:
            return
        job.status = AudioJobStatus.RUNNING
        job.started_at = _now()
        self.session.commit()
        items = list(self.session.scalars(select(AudioJobItem).where(AudioJobItem.job_id == job.id).order_by(AudioJobItem.id)))
        for item in items:
            self.session.refresh(job)
            if job.cancel_requested:
                item.status = AudioJobItemStatus.CANCELLED
                asset = self.session.get(AudioAsset, item.asset_id)
                if asset.status == AudioAssetStatus.QUEUED:
                    asset.status = AudioAssetStatus.PENDING
                self.session.commit()
                continue
            asset = self.session.get(AudioAsset, item.asset_id)
            item.status = AudioJobItemStatus.GENERATING
            asset.status = AudioAssetStatus.GENERATING
            self.session.commit()
            for attempt in range(job.max_retries + 1):
                item.attempts += 1
                # Persist the attempt before I/O. A refresh would otherwise
                # autoflush this dirty counter and hold SQLite's write lock
                # throughout synthesis, blocking review edits/cancellation.
                self.session.commit()
                try:
                    ensure_current_audio_input(self.session,asset)
                    source=(asset.synthesis_text_override,asset.adapted_text,asset.style_id,asset.speed,asset.pitch,asset.input_fingerprint)
                    wav = self.engine.synthesize(asset.synthesis_text_override or asset.adapted_text, asset.style_id, asset.speed, asset.pitch)
                    self.session.refresh(asset)
                    ensure_current_audio_input(self.session,asset)
                    current=(asset.synthesis_text_override,asset.adapted_text,asset.style_id,asset.speed,asset.pitch,asset.input_fingerprint)
                    if current!=source or asset.status!=AudioAssetStatus.GENERATING:
                        raise ValueError('音频来源或合成参数在生成期间已变化，请重新生成')
                    stored = self.storage.store(asset.id, asset.input_fingerprint, wav)
                    asset.wav_relative_path = stored.wav_relative_path
                    asset.mp3_relative_path = stored.mp3_relative_path
                    asset.duration_ms = stored.duration_ms
                    asset.size_bytes = stored.size_bytes
                    asset.sha256 = stored.sha256
                    asset.error_summary = None
                    asset.status = AudioAssetStatus.GENERATED
                    if job.scope == 'private-auto':
                        from .private_audio import publish_automatic_audio
                        publish_automatic_audio(self.session, asset)
                    item.status = AudioJobItemStatus.COMPLETED
                    item.error_summary = None
                    job.completed_count += 1
                    break
                except RetryableTtsError as exc:
                    if attempt < job.max_retries:
                        continue
                    item.error_summary = str(exc)
                except Exception as exc:
                    item.error_summary = str(exc)
                item.status = AudioJobItemStatus.FAILED
                if asset.status not in (AudioAssetStatus.STALE,AudioAssetStatus.ARCHIVED):
                    asset.status = AudioAssetStatus.FAILED
                    asset.error_summary = item.error_summary
                job.failed_count += 1
                break
            self.session.commit()
            from .grammar_release import try_auto_release
            try_auto_release(self.session,self.session.get(Card,asset.card_id))
            self.session.commit()
        job.finished_at = _now()
        if job.cancel_requested:
            job.status = AudioJobStatus.CANCELLED
        elif job.failed_count and job.completed_count:
            job.status = AudioJobStatus.PARTIAL
        elif job.failed_count:
            job.status = AudioJobStatus.FAILED
        else:
            job.status = AudioJobStatus.COMPLETED
        self.session.commit()

    def cancel_job(self, job_id: int) -> AudioJob:
        job = self.session.get(AudioJob, job_id)
        if job is None:
            raise KeyError(job_id)
        job.cancel_requested = True
        self.session.commit()
        return job

    def recover_interrupted(self) -> None:
        jobs = list(self.session.scalars(select(AudioJob).where(
            AudioJob.status.in_([AudioJobStatus.RUNNING, AudioJobStatus.QUEUED])
        )))
        for job in jobs:
            job.status = AudioJobStatus.FAILED
            job.error_summary = "后台上次运行时音频任务中断，可以重试"
            for item in self.session.scalars(select(AudioJobItem).where(
                AudioJobItem.job_id == job.id,
                AudioJobItem.status.in_([AudioJobItemStatus.GENERATING, AudioJobItemStatus.QUEUED]),
            )):
                item.status = AudioJobItemStatus.FAILED
                item.error_summary = "音频生成中断，可以重试"
                asset = self.session.get(AudioAsset, item.asset_id)
                asset.status = AudioAssetStatus.PENDING if job.scope == 'private-auto' else AudioAssetStatus.FAILED
                asset.error_summary = item.error_summary
        self.session.commit()


class AudioJobRunner:
    def __init__(self, session_factory, engine, storage):
        self.session_factory = session_factory
        self.engine = engine
        self.storage = storage
        self.queue = queue.Queue()
        self.thread = None
        self.stopping = threading.Event()

    def start(self):
        with self.session_factory() as session:
            AudioJobService(session, self.engine, self.storage).recover_interrupted()
        self.stopping.clear()
        self.thread = threading.Thread(target=self._work, daemon=True, name="omedetou-audio")
        self.thread.start()

    def stop(self):
        self.stopping.set()
        self.queue.put(None)
        if self.thread:
            self.thread.join(timeout=5)

    def enqueue(self, job_id: int):
        self.queue.put(job_id)

    def _work(self):
        while not self.stopping.is_set():
            job_id = self.queue.get()
            try:
                if job_id is None:
                    break
                with self.session_factory() as session:
                    AudioJobService(session, self.engine, self.storage).run(job_id)
            except Exception as exc:
                logging.getLogger(__name__).exception('Audio job %s interrupted',job_id)
                try:
                    self._record_failure(job_id,exc)
                except Exception:
                    # A database outage must not kill the worker. Startup recovery
                    # will mark this still-open job retryable when storage returns.
                    logging.getLogger(__name__).exception('Could not record audio job %s failure',job_id)
            finally:
                self.queue.task_done()

    def _record_failure(self,job_id,error):
        with self.session_factory() as session:
            job=session.get(AudioJob,job_id)
            if job is None:
                return
            message=f'音频任务异常中断，可以重试：{error}'[:1000]
            job.status=AudioJobStatus.FAILED
            job.error_summary=message
            job.finished_at=_now()
            items=list(session.scalars(select(AudioJobItem).where(AudioJobItem.job_id==job_id)))
            for item in items:
                if item.status not in (AudioJobItemStatus.QUEUED,AudioJobItemStatus.GENERATING):
                    continue
                item.status=AudioJobItemStatus.FAILED
                item.error_summary=message
                asset=session.get(AudioAsset,item.asset_id)
                if asset and asset.status in (AudioAssetStatus.QUEUED,AudioAssetStatus.GENERATING):
                    asset.status=AudioAssetStatus.FAILED
                    asset.error_summary=message
            job.failed_count=sum(item.status==AudioJobItemStatus.FAILED for item in items)
            session.commit()


__all__ = ["AudioJobRunner", "AudioJobService", "NonRetryableAudioError"]
