from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy import select

from ..audio_jobs import AudioJobService
from ..models import AudioAsset, AudioAssetStatus, AudioJob, AudioJobItem, AudioJobItemStatus, AudioJobStatus, Card, WorkflowStatus
from ..audio_assets import AudioPreset, delete_audio_asset, sync_published_audio_assets,ensure_reviewed_audio_source,audio_is_live
from ..schemas import AudioGenerateRequest, AudioOverrideRequest, AudioRejectRequest, AudioVersionRequest, AudioVoiceRequest
from ..tts_engine import TtsResponseError
from ..auth_context import require_active_verified_user

router = APIRouter(prefix="/api/audio", tags=["audio"])
APPROVED_STYLE_IDS = frozenset({1937616896, 606865152, 1628969216})


def _approved_voices(engine) -> list[dict]:
    return [voice for voice in engine.voices() if voice["style_id"] in APPROVED_STYLE_IDS]


def _asset_payload(asset: AudioAsset, import_batch_id: int | None = None,
                   card_payload: dict | None = None) -> dict:
    content = (card_payload or {}).get("content") or {}
    source = (card_payload or {}).get("source") or {}
    return {"id": asset.id, "card_id": asset.card_id, "kind": asset.kind, "usage_index": asset.usage_index,
            "source_text": asset.source_text, "adapted_text": asset.adapted_text,
            "synthesis_text_override": asset.synthesis_text_override,
            "effective_text": asset.synthesis_text_override or asset.adapted_text, "status": asset.status.value,
            "version_number": asset.version_number, "duration_ms": asset.duration_ms, "size_bytes": asset.size_bytes,
            "sha256": asset.sha256, "error_summary": asset.error_summary,
            "model_uuid": asset.model_uuid, "voice_name": asset.voice_name, "style_id": asset.style_id,
            "published_at": asset.published_at.isoformat() if asset.published_at else None,
            "import_batch_id": import_batch_id, "grammar": content.get("grammar"),
            "source": {"document_type": source.get("document_type"), "display": source.get("display"),
                       "level": source.get("level")}}


def _job_payload(job: AudioJob) -> dict:
    return {"id": job.id, "scope": job.scope, "status": job.status.value, "requested_count": job.requested_count,
            "completed_count": job.completed_count, "failed_count": job.failed_count,
            "cancel_requested": job.cancel_requested, "error_summary": job.error_summary}


def _asset(session, asset_id: int) -> AudioAsset:
    asset = session.get(AudioAsset, asset_id)
    if asset is None:
        raise HTTPException(404, "音频资产不存在")
    return asset


def _check_version(asset: AudioAsset, expected: int) -> None:
    if asset.version_number != expected:
        raise HTTPException(409, f"音频版本已变更，当前为 {asset.version_number}")


def _require_idle(assets):
    if any(asset.status in (AudioAssetStatus.QUEUED,AudioAssetStatus.GENERATING) for asset in assets):
        raise HTTPException(409,'音频正在生成，请等待完成或取消任务后再修改')


def _freeze_audio_release(session,card_id):
    card=session.get(Card,card_id)
    if card and card.published_payload:
        from ..grammar_release import ensure_release
        ensure_release(session,card).auto_release=False


def _current_card_assets(session, card_id: str) -> list[AudioAsset]:
    rows = list(session.scalars(select(AudioAsset).where(
        AudioAsset.card_id == card_id,
        AudioAsset.status.not_in([AudioAssetStatus.STALE, AudioAssetStatus.ARCHIVED]),
    ).order_by(AudioAsset.id.desc())))
    current: dict[str, AudioAsset] = {}
    for asset in rows:
        current.setdefault(asset.slot_key, asset)
    return sorted(current.values(), key=lambda item: (item.kind != "title", item.usage_index or 0))


@router.get("/assets")
def list_assets(request: Request, status: str | None = None, card_id: str | None = None,
                import_batch_id: int | None = None,
                book_title: str | None = None, q: str = '', document_type: str | None = None, level: str | None = None,
                page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)):
    with request.app.state.session_factory() as session:
        rows = list(session.execute(
            select(AudioAsset, Card.import_batch_id, Card.published_payload).join(Card, Card.id == AudioAsset.card_id)
            .where(
                Card.workflow_status == WorkflowStatus.PUBLISHED,
                Card.published_payload.is_not(None),
                AudioAsset.status.not_in([AudioAssetStatus.STALE, AudioAssetStatus.ARCHIVED]),
            )
            .order_by(AudioAsset.card_id, AudioAsset.slot_key, AudioAsset.id.desc())
        ))
        if card_id:
            rows = [row for row in rows if row[0].card_id == card_id]
        if book_title:
            from ..textbooks import book_scope
            rows = [row for row in rows if book_scope(row[2]) == book_title]
        if import_batch_id is not None:
            rows = [row for row in rows if row[1] == import_batch_id]
        # One current asset per slot; older successful renditions are not extra work.
        unique={}
        for row in rows:unique.setdefault((row[0].card_id,row[0].slot_key),row)
        cards={}
        for row in unique.values():cards.setdefault(row[0].card_id,[]).append(row)
        def matches(group):
            payload=group[0][2] or {};source=payload.get('source',{})
            if document_type and source.get('document_type')!=document_type:return False
            if level and (bool(source.get('level')) if level=='none' else source.get('level')!=level):return False
            text=' '.join(str(value) for value in [payload.get('content',{}).get('grammar'),source.get('display'),*[row[0].source_text for row in group]] if value)
            return not q.strip() or q.strip().casefold() in text.casefold()
        cards={key:group for key,group in cards.items() if matches(group)}
        status_groups={
            'failed':{AudioAssetStatus.FAILED},
            'generating':{AudioAssetStatus.QUEUED,AudioAssetStatus.GENERATING},
            'pending':{AudioAssetStatus.PENDING},
            'generated':{AudioAssetStatus.GENERATED},
            'approved':{AudioAssetStatus.APPROVED},
            'published':{AudioAssetStatus.PUBLISHED},
        }
        def category(group):
            return next((key for key,states in status_groups.items() if any(row[0].status in states for row in group)),'pending')
        categories={key:category(group) for key,group in cards.items()}
        status_counts={'all':len(cards),**{key:sum(value==key for value in categories.values()) for key in status_groups}}
        selected=[key for key in cards if not status or status=='all' or categories[key]==status]
        card_total=len(selected);start=(page-1)*page_size
        rows=[row for key in selected[start:start+page_size] for row in cards[key]]
        asset_total=sum(len(cards[key]) for key in selected)
        return {'items':[_asset_payload(asset,batch_id,payload) for asset,batch_id,payload in rows],
                'total':asset_total,'asset_total':asset_total,'card_total':card_total,'page':page,'page_size':page_size,
                'pages':max(1,(card_total+page_size-1)//page_size),'grouped':True,'status_counts':status_counts}



@router.get("/health")
def audio_health(request: Request):
    available = request.app.state.tts_engine.health()
    return {"engine": "AivisSpeech Engine", "available": available,
            "message": "语音引擎已连接" if available else "AivisSpeech 未启动或无法连接"}


@router.get("/voices")
def audio_voices(request: Request):
    try:
        return {"items": _approved_voices(request.app.state.tts_engine)}
    except TtsResponseError as exc:
        raise HTTPException(503, str(exc)) from exc


@router.post("/cards/{card_id}/regenerate", status_code=202)
def regenerate_card(card_id: str, payload: AudioVoiceRequest, request: Request):
    from uuid import uuid4
    try:
        with request.app.state.session_factory() as session:
            _require_idle(list(session.scalars(select(AudioAsset).where(AudioAsset.card_id==card_id))))
            ensure_reviewed_audio_source(session.get(Card,card_id))
        voices = _approved_voices(request.app.state.tts_engine)
        voice = next((item for item in voices if item["style_id"] == payload.style_id), None)
        if voice is None:
            raise HTTPException(409, "所选声音当前不可用")
        preset = AudioPreset(
            model_uuid=voice["model_uuid"], voice_name=voice["voice_name"], style_id=voice["style_id"],
            preset_version=f"style-{voice['style_id']}-manual-{uuid4().hex}",
        )
        with request.app.state.session_factory() as session:
            _require_idle(list(session.scalars(select(AudioAsset).where(AudioAsset.card_id==card_id))))
            card = session.get(Card, card_id)
            if card is None or card.published_payload is None:
                raise HTTPException(404, "已发布卡片不存在")
            ensure_reviewed_audio_source(card)
            _freeze_audio_release(session,card_id)
            assets = sync_published_audio_assets(session, card, preset)
            current_ids = {asset.id for asset in assets}
            obsolete = list(session.scalars(select(AudioAsset).where(
                AudioAsset.card_id == card_id,
                AudioAsset.id.not_in(current_ids),
                AudioAsset.status != AudioAssetStatus.PUBLISHED,
            )))
            for obsolete_asset in obsolete:
                delete_audio_asset(session, request.app.state.audio_storage, obsolete_asset)
            session.flush()
            job = AudioJobService(session, request.app.state.tts_engine, request.app.state.audio_storage).create_job(
                [asset.id for asset in assets], scope="card")
            result = _job_payload(job)
        if not getattr(job, "_audio_reused", False):
            request.app.state.audio_job_runner.enqueue(job.id)
        return result
    except TtsResponseError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/cards/{card_id}/approve")
def approve_card(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        assets = _current_card_assets(session, card_id)
        if not assets:
            raise HTTPException(404, "卡片没有可审核音频")
        if any(asset.status != AudioAssetStatus.GENERATED for asset in assets):
            raise HTTPException(409, "本卡全部音频生成完成后才能整卡通过")
        _freeze_audio_release(session,card_id)
        for asset in assets:
            asset.status = AudioAssetStatus.APPROVED
            asset.version_number += 1
        session.commit()
        return {"items": [_asset_payload(asset) for asset in assets]}


@router.post("/cards/{card_id}/publish")
def publish_card(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        assets = _current_card_assets(session, card_id)
        if not assets:
            raise HTTPException(404, "卡片没有可发布音频")
        if any(asset.status != AudioAssetStatus.APPROVED or not asset.mp3_relative_path for asset in assets):
            raise HTTPException(409, "本卡全部音频通过后才能整卡发布")
        _freeze_audio_release(session,card_id)
        slots = {asset.slot_key for asset in assets}
        old_published = list(session.scalars(select(AudioAsset).where(
            AudioAsset.card_id == card_id,
            AudioAsset.slot_key.in_(slots),
            AudioAsset.status == AudioAssetStatus.PUBLISHED,
        )))
        for old in old_published:
            old.status = AudioAssetStatus.ARCHIVED
            old.version_number += 1
        session.flush()
        published_at = datetime.now(timezone.utc)
        for asset in assets:
            asset.status = AudioAssetStatus.PUBLISHED
            asset.published_at = published_at
            asset.version_number += 1
        session.commit()
        for old in old_published:
            delete_audio_asset(session, request.app.state.audio_storage, old)
        session.commit()
        return {"items": [_asset_payload(asset) for asset in assets]}


@router.post("/cards/{card_id}/unpublish")
def unpublish_card(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        assets = _current_card_assets(session, card_id)
        if not assets:
            raise HTTPException(404, "卡片没有已发布音频")
        if any(asset.status != AudioAssetStatus.PUBLISHED for asset in assets):
            raise HTTPException(409, "只能将整卡已发布音频放回待发布")
        _freeze_audio_release(session,card_id)
        for asset in assets:
            asset.status = AudioAssetStatus.APPROVED
            asset.published_at = None
            asset.version_number += 1
        session.commit()
        return {"items": [_asset_payload(asset) for asset in assets]}


@router.delete("/cards/{card_id}")
def delete_card_audio(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        assets = list(session.scalars(select(AudioAsset).where(AudioAsset.card_id == card_id)))
        if not assets:
            raise HTTPException(404, "卡片没有音频记录")
        _require_idle(assets)
        _freeze_audio_release(session,card_id)
        for asset in assets:
            if audio_is_live(session,asset.id):
                asset.status=AudioAssetStatus.ARCHIVED
                asset.version_number+=1
                continue
            request.app.state.audio_storage.delete_files(asset.wav_relative_path, asset.mp3_relative_path)
            session.query(AudioJobItem).filter(AudioJobItem.asset_id == asset.id).delete(synchronize_session=False)
            asset.status = AudioAssetStatus.STALE
            asset.wav_relative_path = None
            asset.mp3_relative_path = None
            asset.duration_ms = None
            asset.size_bytes = None
            asset.sha256 = None
            asset.published_at = None
            asset.version_number += 1
        session.commit()
        return {"card_id": card_id, "deleted": len(assets)}


@router.get("/assets/{asset_id}")
def get_asset(asset_id: int, request: Request):
    with request.app.state.session_factory() as session:
        return _asset_payload(_asset(session, asset_id))


@router.post("/jobs", status_code=202)
def create_job(payload: AudioGenerateRequest, request: Request):
    try:
        with request.app.state.session_factory() as session:
            job = AudioJobService(session, request.app.state.tts_engine, request.app.state.audio_storage).create_job(
                payload.asset_ids, scope=payload.scope, import_batch_id=payload.import_batch_id)
            result = _job_payload(job); job_id = job.id
        if not getattr(job, "_audio_reused", False):
            request.app.state.audio_job_runner.enqueue(job_id)
        return result
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/jobs/{job_id}")
def get_job(job_id: int, request: Request):
    with request.app.state.session_factory() as session:
        job = session.get(AudioJob, job_id)
        if job is None: raise HTTPException(404, "音频任务不存在")
        items = list(session.scalars(select(AudioJobItem).where(AudioJobItem.job_id == job.id).order_by(AudioJobItem.id)))
        return {**_job_payload(job), "items": [{"asset_id": item.asset_id, "status": item.status.value,
                "attempts": item.attempts, "error_summary": item.error_summary} for item in items]}


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: int, request: Request):
    try:
        with request.app.state.session_factory() as session:
            return _job_payload(AudioJobService(session, request.app.state.tts_engine, request.app.state.audio_storage).cancel_job(job_id))
    except KeyError as exc:
        raise HTTPException(404, "音频任务不存在") from exc


@router.post("/jobs/{job_id}/retry", status_code=202)
def retry_job(job_id: int, request: Request):
    with request.app.state.session_factory() as session:
        job = session.get(AudioJob, job_id)
        if job is None:
            raise HTTPException(404, "音频任务不存在")
        failed_ids = list(session.scalars(select(AudioJobItem.asset_id).where(
            AudioJobItem.job_id == job_id,
            AudioJobItem.status.in_([AudioJobItemStatus.FAILED, AudioJobItemStatus.CANCELLED]),
        )))
        if not failed_ids:
            raise HTTPException(409, "任务没有可重试的失败项")
        retried = AudioJobService(session, request.app.state.tts_engine, request.app.state.audio_storage).create_job(
            failed_ids, scope=job.scope, import_batch_id=job.import_batch_id,
        )
        result = _job_payload(retried)
        if not getattr(retried, "_audio_reused", False):
            request.app.state.audio_job_runner.enqueue(retried.id)
        return result


@router.put("/assets/{asset_id}/override")
def save_override(asset_id: int, payload: AudioOverrideRequest, request: Request):
    with request.app.state.session_factory() as session:
        asset = _asset(session, asset_id); _check_version(asset, payload.expected_version)
        _require_idle([asset])
        if asset.status == AudioAssetStatus.PUBLISHED: raise HTTPException(409, "已发布音频不能直接修改")
        _freeze_audio_release(session,asset.card_id)
        text = payload.text.strip()
        fingerprint = hashlib.sha256(f"{asset.input_fingerprint}\0override\0{text}".encode()).hexdigest()
        replacement = session.scalar(select(AudioAsset).where(
            AudioAsset.card_id == asset.card_id,
            AudioAsset.slot_key == asset.slot_key,
            AudioAsset.input_fingerprint == fingerprint,
        ))
        if replacement is not None:
            _require_idle([replacement])
        if replacement is None:
            replacement = AudioAsset(
                card_id=asset.card_id, usage_index=asset.usage_index, slot_key=asset.slot_key, kind=asset.kind,
                source_text=asset.source_text, adapted_text=asset.adapted_text,
                synthesis_text_override=text, input_fingerprint=fingerprint,
                engine=asset.engine, engine_version=asset.engine_version, model_uuid=asset.model_uuid,
                voice_name=asset.voice_name, style_id=asset.style_id, preset_version=asset.preset_version,
                speed=asset.speed, pitch=asset.pitch, status=AudioAssetStatus.PENDING,
            )
            session.add(replacement)
        if replacement.status == AudioAssetStatus.STALE:
            replacement.status = AudioAssetStatus.PENDING
        delete_audio_asset(session, request.app.state.audio_storage, asset)
        session.commit(); return _asset_payload(replacement)


@router.post("/assets/{asset_id}/approve")
def approve_asset(asset_id: int, payload: AudioVersionRequest, request: Request):
    with request.app.state.session_factory() as session:
        asset = _asset(session, asset_id); _check_version(asset, payload.expected_version)
        if asset.status != AudioAssetStatus.GENERATED: raise HTTPException(409, "只能审核已生成的音频")
        _freeze_audio_release(session,asset.card_id)
        asset.status = AudioAssetStatus.APPROVED; asset.version_number += 1
        session.commit(); return _asset_payload(asset)


@router.post("/assets/{asset_id}/reject")
def reject_asset(asset_id: int, payload: AudioRejectRequest, request: Request):
    with request.app.state.session_factory() as session:
        asset = _asset(session, asset_id); _check_version(asset, payload.expected_version)
        if asset.status not in {AudioAssetStatus.GENERATED, AudioAssetStatus.APPROVED}: raise HTTPException(409, "当前音频不在可驳回状态")
        _freeze_audio_release(session,asset.card_id)
        asset.status = AudioAssetStatus.FAILED; asset.error_summary = payload.reason; asset.version_number += 1
        session.commit(); return _asset_payload(asset)


@router.post("/assets/{asset_id}/publish")
def publish_asset(asset_id: int, payload: AudioVersionRequest, request: Request):
    with request.app.state.session_factory() as session:
        asset = _asset(session, asset_id); _check_version(asset, payload.expected_version)
        if asset.status != AudioAssetStatus.APPROVED or not asset.mp3_relative_path:
            raise HTTPException(409, "只能发布已审核且文件完整的音频")
        _freeze_audio_release(session,asset.card_id)
        old_published = list(session.scalars(select(AudioAsset).where(AudioAsset.card_id == asset.card_id,
                AudioAsset.slot_key == asset.slot_key, AudioAsset.status == AudioAssetStatus.PUBLISHED, AudioAsset.id != asset.id)))
        for old in old_published:
            old.status = AudioAssetStatus.ARCHIVED; old.version_number += 1
        session.flush()
        asset.status = AudioAssetStatus.PUBLISHED; asset.published_at = datetime.now(timezone.utc); asset.version_number += 1
        session.commit()
        for old in old_published:
            delete_audio_asset(session, request.app.state.audio_storage, old)
        session.commit(); return _asset_payload(asset)


def _media_response(asset_id: int, request: Request, *, published_only: bool):
    with request.app.state.session_factory() as session:
        asset = _asset(session, asset_id)
        if published_only:
            from ..textbooks import visible_card, request_user_id
            from ..models import Card
            if not visible_card(session, session.get(Card, asset.card_id), request_user_id(request)):
                raise HTTPException(404, "音频不存在")
        if published_only:
            try:
                from ..grammar_release import audio_is_released
                released=audio_is_released(session,asset)
            except ModuleNotFoundError as exc:
                if exc.name != 'omedetou_admin.grammar_release':
                    raise
                released=asset.status==AudioAssetStatus.PUBLISHED
            if not released:
                raise HTTPException(404,'音频未发布')
        if not asset.mp3_relative_path: raise HTTPException(404, "音频文件不存在")
        try: path = request.app.state.audio_storage.resolve_public(asset.mp3_relative_path)
        except ValueError as exc: raise HTTPException(404, "音频路径无效") from exc
        if not path.is_file(): raise HTTPException(404, "音频文件不存在")
        return FileResponse(path, media_type="audio/mpeg", filename=f"audio-{asset.id}.mp3", headers={"Cache-Control": "private, no-store"})


@router.get("/assets/{asset_id}/preview")
def preview_asset(asset_id: int, request: Request): return _media_response(asset_id, request, published_only=False)


@router.get("/public/{asset_id}", dependencies=[Depends(require_active_verified_user)])
def public_asset(asset_id: int, request: Request): return _media_response(asset_id, request, published_only=True)
