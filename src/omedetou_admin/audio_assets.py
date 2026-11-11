from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import AudioAsset, AudioAssetStatus, AudioJobItem, Card, WorkflowStatus


STRUCTURE_SYMBOLS = re.compile(r"[～〜~+＋／/]+")
OPTIONAL_READING = re.compile(r"[（(]([^）)]+)[）)]")
REPEATED_PAUSES = re.compile(r"(?:\s*、\s*)+")


@dataclass(frozen=True)
class AudioPreset:
    engine: str = "AivisSpeech Engine"
    engine_version: str = "1.2.0"
    model_uuid: str = "6d11c6c2-f4a4-4435-887e-23dd60f8b8dd"
    voice_name: str = "にせ / Normal"
    style_id: int = 1937616896
    preset_version: str = "nise-normal-v1"
    title_speed: float = 0.9
    example_speed: float = 1.0
    pitch: float = 0.0


DEFAULT_AUDIO_PRESET = AudioPreset()


def audio_is_live(session,asset_id):
    try:
        from .grammar_release import audio_is_live as referenced
    except ModuleNotFoundError as exc:
        if exc.name != 'omedetou_admin.grammar_release':
            raise
        return False
    return referenced(session,asset_id)


def ensure_reviewed_audio_source(card):
    if card is None or card.published_payload is None:
        raise ValueError('卡片尚未审核生成，请先审核生成知识卡片')
    if card.workflow_status != WorkflowStatus.PUBLISHED or any((card.draft_payload or {}).get(field)!=(card.published_payload or {}).get(field) for field in ('content','source')):
        raise ValueError('存在未审核的卡片草稿，请先审核生成后再生成音频')


def delete_audio_asset(session: Session, storage, asset: AudioAsset) -> bool:
    if audio_is_live(session,asset.id):
        return False
    storage.delete_files(asset.wav_relative_path, asset.mp3_relative_path)
    session.execute(delete(AudioJobItem).where(AudioJobItem.asset_id == asset.id))
    session.delete(asset)
    return True


def purge_obsolete_audio_assets(session: Session, storage) -> int:
    obsolete = list(session.scalars(select(AudioAsset).where(
        AudioAsset.status.in_([AudioAssetStatus.STALE, AudioAssetStatus.ARCHIVED])
    )))
    deleted=0
    for asset in obsolete:
        deleted+=bool(delete_audio_asset(session, storage, asset))
    session.commit()
    return deleted


def adapt_title_text(source: str) -> str:
    text = OPTIONAL_READING.sub(r"\1", source)
    text = STRUCTURE_SYMBOLS.sub("、", text)
    text = REPEATED_PAUSES.sub("、", text)
    return text.strip(" 、")


def fingerprint_audio_input(*, kind: str, source_text: str, adapted_text: str, preset: AudioPreset) -> str:
    payload = {
        "kind": kind,
        "source_text": source_text,
        "adapted_text": adapted_text,
        "preset": asdict(preset),
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _desired_assets(card: Card, preset: AudioPreset, *, require_card_audio=True) -> list[dict]:
    payload = card.published_payload or {}
    content = payload.get("content") or {}
    desired: list[dict] = []
    reading = content.get("reading")
    from .learning_modes import modes
    selected=modes(payload,require_card_audio=require_card_audio)
    if 'title_audio' in selected and isinstance(reading, str) and reading.strip():
        source = reading.strip()
        from omedetou_cards.reading import clean_title_reading
        desired.append({"kind": "title", "usage_index": None, "slot_key": "title", "source_text": source, "adapted_text": adapt_title_text(clean_title_reading(source, content.get('grammar'))), "speed": preset.title_speed})
    for index, usage in enumerate(content.get("usages") or [] if 'example_audio' in selected else []):
        japanese = (usage.get("example") or {}).get("ja")
        if isinstance(japanese, str) and japanese.strip():
            source = japanese.strip()
            desired.append({"kind": "example", "usage_index": index, "slot_key": f"example:{index}", "source_text": source, "adapted_text": source, "speed": preset.example_speed})
    return desired


def ensure_current_audio_input(session,asset):
    card=session.get(Card,asset.card_id)
    if card is not None:
        session.refresh(card)
    ensure_reviewed_audio_source(card)
    desired=next((item for item in _desired_assets(card,DEFAULT_AUDIO_PRESET) if item['slot_key']==asset.slot_key),None)
    if desired is None or any(getattr(asset,field)!=desired[field] for field in ('kind','usage_index','source_text','adapted_text')):
        raise ValueError('音频来源已变化，请按最新审核内容重新生成')


def sync_published_audio_assets(session: Session, card: Card, preset: AudioPreset = DEFAULT_AUDIO_PRESET, *, preserve_existing=False, reuse_compatible=False) -> list[AudioAsset]:
    desired = _desired_assets(card, preset,require_card_audio=not preserve_existing)
    current_slots = {item["slot_key"] for item in desired}
    existing_assets = list(session.scalars(select(AudioAsset).where(AudioAsset.card_id == card.id)))
    for asset in existing_assets:
        if not preserve_existing and asset.slot_key not in current_slots and asset.status != AudioAssetStatus.ARCHIVED:
            asset.status = AudioAssetStatus.STALE

    result: list[AudioAsset] = []
    for item in desired:
        if reuse_compatible:
            compatible=[asset for asset in existing_assets if asset.status not in {AudioAssetStatus.STALE,AudioAssetStatus.ARCHIVED}
                and all(getattr(asset,key)==item[key] for key in ('slot_key','kind','usage_index','source_text','adapted_text'))]
            if compatible:
                result.append(max(compatible,key=lambda asset:asset.id));continue
        if preserve_existing:
            matching=[asset for asset in existing_assets if asset.slot_key==item['slot_key']]
            if matching:
                result.append(max(matching,key=lambda asset:asset.id))
                continue
        fingerprint = fingerprint_audio_input(
            kind=item["kind"],
            source_text=item["source_text"],
            adapted_text=item["adapted_text"],
            preset=preset,
        )
        asset = session.scalar(
            select(AudioAsset).where(
                AudioAsset.card_id == card.id,
                AudioAsset.slot_key == item["slot_key"],
                AudioAsset.input_fingerprint == fingerprint,
            )
        )
        if asset is None:
            for previous in existing_assets:
                if previous.slot_key == item["slot_key"] and previous.status != AudioAssetStatus.PUBLISHED:
                    previous.status = AudioAssetStatus.STALE
            asset = AudioAsset(
                card_id=card.id,
                usage_index=item["usage_index"],
                slot_key=item["slot_key"],
                kind=item["kind"],
                source_text=item["source_text"],
                adapted_text=item["adapted_text"],
                input_fingerprint=fingerprint,
                engine=preset.engine,
                engine_version=preset.engine_version,
                model_uuid=preset.model_uuid,
                voice_name=preset.voice_name,
                style_id=preset.style_id,
                preset_version=preset.preset_version,
                speed=item["speed"],
                pitch=preset.pitch,
                status=AudioAssetStatus.PENDING,
            )
            session.add(asset)
            session.flush()
            existing_assets.append(asset)
        result.append(asset)
    return result


def sync_existing_published_audio_assets(
    session: Session, preset: AudioPreset = DEFAULT_AUDIO_PRESET,
) -> int:
    unpublished_assets = session.scalars(
        select(AudioAsset)
        .join(Card, Card.id == AudioAsset.card_id)
        .where(
            Card.workflow_status != WorkflowStatus.PUBLISHED,
            AudioAsset.status.not_in([
                AudioAssetStatus.PUBLISHED,
                AudioAssetStatus.STALE,
                AudioAssetStatus.ARCHIVED,
            ]),
        )
    ).all()
    for asset in unpublished_assets:
        asset.status = AudioAssetStatus.STALE

    assets: list[AudioAsset] = []
    cards = session.scalars(select(Card).where(
        Card.workflow_status == WorkflowStatus.PUBLISHED,
        Card.published_payload.is_not(None),
    )).all()
    for card in cards:
        assets.extend(sync_published_audio_assets(session, card, preset,preserve_existing=True))
    session.commit()
    return len(assets)
