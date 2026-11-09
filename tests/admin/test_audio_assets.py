from __future__ import annotations

import copy

from sqlalchemy import inspect, select

from omedetou_admin.audio_assets import (
    DEFAULT_AUDIO_PRESET,
    adapt_title_text,
    sync_existing_published_audio_assets,
    sync_published_audio_assets,
)
from omedetou_admin.models import AudioAsset, AudioAssetStatus, Card, WorkflowStatus


def published_payload(*, reading: str = "～（よ）うが／～（よ）うと", second: bool = True) -> dict:
    usages = [
        {
            "meaning": "示例一",
            "connection": None,
            "collocations": [],
            "example": {
                "ja": "雨が降ろうが、出かけます。",
                "reading": "あめがふろうが、でかけます。",
                "zh": "即使下雨也出门。",
                "highlights": [],
            },
            "notes": None,
        }
    ]
    if second:
        usages.append(
            {
                "meaning": "示例二",
                "connection": None,
                "collocations": [],
                "example": {
                    "ja": "誰に反対されようと、続けます。",
                    "reading": "だれにはんたいされようと、つづけます。",
                    "zh": "不管谁反对都会继续。",
                    "highlights": [],
                },
                "notes": None,
            }
        )
    return {
        "id": "card_audio_test",
        "content": {"grammar": "～（よ）うが／～（よ）うと", "reading": reading, "variants": [], "usages": usages},
        "source": {"document_title": "测试", "document_type": "ordinary_pdf", "display": "测试"},
        "review": {"status": "ready", "issues": []},
    }


def add_published_card(db_session, payload: dict | None = None) -> Card:
    value = payload or published_payload()
    card = Card(
        id=value["id"],
        workflow_status=WorkflowStatus.PUBLISHED,
        original_payload=copy.deepcopy(value),
        draft_payload=copy.deepcopy(value),
        published_payload=copy.deepcopy(value),
        version_number=1,
    )
    db_session.add(card)
    db_session.commit()
    return card


def test_audio_migration_creates_versioned_asset_and_job_tables(db_session) -> None:
    tables = set(inspect(db_session.get_bind()).get_table_names())
    indexes = inspect(db_session.get_bind()).get_indexes("audio_assets")

    assert {"audio_assets", "audio_jobs", "audio_job_items"} <= tables
    assert any(item["name"] == "uq_audio_asset_published_slot" and item["unique"] for item in indexes)


def test_title_adapter_removes_structure_marks_without_mutating_source() -> None:
    source = "～（よ）うが／～（よ）うと＋名詞~"

    assert adapt_title_text(source) == "ようが、ようと、名詞"
    assert source == "～（よ）うが／～（よ）うと＋名詞~"


def test_sync_uses_title_reading_and_japanese_examples(db_session) -> None:
    card = add_published_card(db_session)

    assets = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()

    assert [(item.kind, item.usage_index, item.source_text, item.adapted_text) for item in assets] == [
        ("title", None, "～（よ）うが／～（よ）うと", "ようが、ようと"),
        ("example", 0, "雨が降ろうが、出かけます。", "雨が降ろうが、出かけます。"),
        ("example", 1, "誰に反対されようと、続けます。", "誰に反対されようと、続けます。"),
    ]
    assert all(item.status == AudioAssetStatus.PENDING for item in assets)
    assert all(item.model_uuid == "6d11c6c2-f4a4-4435-887e-23dd60f8b8dd" for item in assets)
    assert assets[0].speed == 0.9
    assert assets[1].speed == 1.0


def test_sync_is_idempotent_for_the_same_fingerprint(db_session) -> None:
    card = add_published_card(db_session)
    first = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()

    second = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()

    assert [item.id for item in second] == [item.id for item in first]
    assert len(db_session.scalars(select(AudioAsset)).all()) == 3


def test_startup_sync_backfills_existing_published_cards_idempotently(db_session) -> None:
    add_published_card(db_session)
    assert len(db_session.scalars(select(AudioAsset)).all()) == 0

    first_count = sync_existing_published_audio_assets(db_session)
    second_count = sync_existing_published_audio_assets(db_session)

    assert first_count == 3
    assert second_count == 3
    assert len(db_session.scalars(select(AudioAsset)).all()) == 3


def test_startup_sync_stales_unpublished_card_assets(db_session) -> None:
    card = add_published_card(db_session)
    assets = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    card.workflow_status = WorkflowStatus.ARCHIVED
    db_session.commit()

    count = sync_existing_published_audio_assets(db_session)

    assert count == 0
    assert {db_session.get(AudioAsset, item.id).status for item in assets} == {AudioAssetStatus.STALE}


def test_chinese_only_change_reuses_audio_fingerprints(db_session) -> None:
    card = add_published_card(db_session)
    first = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()
    card.published_payload["content"]["usages"][0]["meaning"] = "修改后的中文"
    card.published_payload["content"]["usages"][0]["example"]["zh"] = "新的翻译"

    second = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()

    assert [item.input_fingerprint for item in second] == [item.input_fingerprint for item in first]
    assert len(db_session.scalars(select(AudioAsset)).all()) == 3


def test_republish_with_fewer_usages_stales_removed_usage_assets(db_session) -> None:
    card = add_published_card(db_session)
    assets = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    assets[-1].status = AudioAssetStatus.PUBLISHED
    db_session.commit()
    card.published_payload = published_payload(second=False)

    current = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()

    removed = db_session.get(AudioAsset, assets[-1].id)
    assert len(current) == 2
    assert removed.status == AudioAssetStatus.STALE


def test_reading_change_creates_new_pending_version_and_keeps_old_published(db_session) -> None:
    card = add_published_card(db_session)
    first = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    first[0].status = AudioAssetStatus.PUBLISHED
    db_session.commit()
    card.published_payload = published_payload(reading="～ようでも")

    current = sync_published_audio_assets(db_session, card, DEFAULT_AUDIO_PRESET)
    db_session.commit()

    titles = list(db_session.scalars(select(AudioAsset).where(AudioAsset.kind == "title").order_by(AudioAsset.id)))
    assert len(titles) == 2
    assert titles[0].status == AudioAssetStatus.PUBLISHED
    assert current[0].status == AudioAssetStatus.PENDING
    assert current[0].input_fingerprint != titles[0].input_fingerprint
    assert [asset.id for asset in current[1:]] == [asset.id for asset in first[1:]]
