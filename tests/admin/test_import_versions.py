from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from omedetou_admin.card_service import CardService, PublishBlocked, VersionConflict
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, CardVersion, ImportConflict, ReviewIssue, WorkflowStatus
from omedetou_admin.schemas import SplitDraftUpdate, UsageCardDraft
from omedetou_cards.ids import build_card_id


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"
V1_1_FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-multi-usage-v1.1.json"
LEGACY_FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-multi-usage.json"


def load_valid_document() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def load_legacy_document() -> dict:
    return json.loads(LEGACY_FIXTURE.read_text(encoding="utf-8"))


def incomplete_scan_document() -> dict:
    document = load_valid_document()
    document["document"] = {"title": "N1-N2扫描教材", "type": "scanned_pdf"}
    card = document["cards"][0]
    card["source"].update(
        document_title="N1-N2扫描教材",
        document_type="scanned_pdf",
        display="扫描教材",
        level=None,
        page=None,
    )
    card["review"] = {
        "status": "needs_review",
        "issues": ["OCR 后无法确定等级和印刷页码"],
        "extraction_method": "mineru_ocr",
    }
    return document


def test_strict_import_stores_original_and_first_version(db_session) -> None:
    result = CardService(db_session).import_document(
        load_valid_document(), filename="lesson12.json", allow_candidate=False
    )

    card = db_session.get(Card, "card_a82f06c01931")
    versions = db_session.scalars(select(CardVersion)).all()
    assert result.imported == 1
    assert result.issues == 0
    assert card.workflow_status == WorkflowStatus.PENDING_REVIEW
    assert card.original_payload == load_valid_document()["cards"][0]
    assert [(item.version_number, item.action) for item in versions] == [(1, "import")]


def test_strict_import_preserves_declared_reading_review_issues(db_session) -> None:
    document = load_valid_document()
    document["cards"][0]["review"] = {
        "status": "needs_review",
        "issues": ["reading:ambiguous_reading: “生”存在多个常见读音"],
        "extraction_method": "mineru_text",
    }

    result = CardService(db_session).import_document(
        document, filename="needs-review.json", allow_candidate=False
    )

    card = db_session.get(Card, "card_a82f06c01931")
    assert result.issues == 1
    assert card.workflow_status == WorkflowStatus.HAS_ISSUES
    assert [(issue.issue_type, issue.message) for issue in card.issues] == [
        ("model_warning", "reading:ambiguous_reading: “生”存在多个常见读音")
    ]
    with pytest.raises(PublishBlocked):
        CardService(db_session).publish(card.id)


def test_legacy_v1_document_imports_with_blocking_reading_issues(db_session) -> None:
    result = CardService(db_session).import_document(
        load_legacy_document(), filename="legacy.json", allow_candidate=False
    )

    card = db_session.get(Card, "card_a82f06c01931")
    issues = db_session.scalars(select(ReviewIssue).order_by(ReviewIssue.issue_type)).all()
    assert result.imported == 1
    assert result.issues == 4
    assert card.workflow_status == WorkflowStatus.HAS_ISSUES
    assert [item.issue_type for item in issues] == [
        "example_reading_missing",
        "example_reading_missing",
        "grammar_highlight_legacy_missing",
        "grammar_reading_missing",
    ]
    with pytest.raises(PublishBlocked):
        CardService(db_session).publish(card.id)


def test_saving_complete_readings_resolves_legacy_missing_issues_and_versions_draft(db_session) -> None:
    service = CardService(db_session)
    service.import_document(load_legacy_document(), filename="legacy.json", allow_candidate=False)
    card = db_session.get(Card, "card_a82f06c01931")
    draft = copy.deepcopy(card.draft_payload)
    draft["content"]["reading"] = "～にしても"
    draft["content"]["usages"][0]["example"]["reading"] = "いそがしいにしても、でんわぐらいかけるべきだ。"
    draft["content"]["usages"][1]["example"]["reading"] = None

    saved = service.save_draft(card.id, draft, expected_version=1)

    assert saved.version_number == 2
    assert {item.issue_type for item in service.cards.unresolved_blocking_issues(card.id)} == {"grammar_highlight_matches_missing"}
    assert db_session.scalars(select(CardVersion).order_by(CardVersion.version_number)).all()[-1].action == "draft"


def test_candidate_import_classifies_missing_scan_metadata(db_session) -> None:
    result = CardService(db_session).import_document(
        incomplete_scan_document(), filename="scan-candidate.json", allow_candidate=True
    )

    card = db_session.get(Card, "card_a82f06c01931")
    issues = db_session.scalars(select(ReviewIssue).order_by(ReviewIssue.issue_type)).all()
    assert result.imported == 1
    assert result.issues == 3
    assert card.workflow_status == WorkflowStatus.HAS_ISSUES
    assert [(item.issue_type, item.blocking) for item in issues] == [
        ("level_missing", True),
        ("model_warning", True),
        ("printed_page_missing", True),
    ]


def test_candidate_without_ids_receives_stable_ids_and_all_cards_are_kept(db_session) -> None:
    document = incomplete_scan_document()
    first = document["cards"][0]
    first.pop("id")
    second = copy.deepcopy(first)
    second["content"]["grammar"] = "～別の候補"
    document["cards"].append(second)

    result = CardService(db_session).import_document(
        document, filename="scan-candidate.json", allow_candidate=True
    )

    cards = db_session.scalars(select(Card).order_by(Card.id)).all()
    assert result.imported == 2
    assert result.issues == 6
    assert len(cards) == 2
    assert all(card.id.startswith("card_") and len(card.id) == 17 for card in cards)
    assert {card.draft_payload["content"]["grammar"] for card in cards} == {"～甲斐があって", "～別の候補"}
    assert all(card.draft_payload["id"] == card.id for card in cards)


def test_v1_1_import_preserves_original_and_normalizes_editable_highlight_draft(db_session) -> None:
    document = json.loads(V1_1_FIXTURE.read_text(encoding="utf-8"))

    result = CardService(db_session).import_document(document, filename="v1.1.json", allow_candidate=False)

    card = db_session.get(Card, document["cards"][0]["id"])
    assert "highlights" not in card.original_payload["content"]["usages"][0]["example"]
    assert card.draft_payload["content"]["usages"][0]["example"]["highlights"] == []
    assert result.issues == 1
    assert [issue.issue_type for issue in card.issues] == ["grammar_highlight_legacy_missing"]


def test_highlight_edit_resolves_issue_and_body_edit_invalidates_range(db_session) -> None:
    document = json.loads(V1_1_FIXTURE.read_text(encoding="utf-8"))
    service = CardService(db_session)
    service.import_document(document, filename="v1.1.json", allow_candidate=False)
    card = db_session.get(Card, document["cards"][0]["id"])
    draft = copy.deepcopy(card.draft_payload)
    draft["content"]["usages"][0]["example"]["highlights"] = [
        {"kind": "grammar", "group": 0, "start": 3, "end": 7, "surface": "にしても"}
    ]

    saved = service.save_draft(card.id, draft, expected_version=1)
    assert not service.cards.unresolved_blocking_issues(card.id)

    changed = copy.deepcopy(saved.draft_payload)
    changed["content"]["usages"][0]["example"]["ja"] = "変更後の正文。"
    service.save_draft(card.id, changed, expected_version=2)
    issues = service.cards.unresolved_blocking_issues(card.id)
    assert {issue.issue_type for issue in issues} == {"grammar_highlight_surface_mismatch"}


def test_publish_rejects_semantically_invalid_highlights_even_without_stored_issues(db_session) -> None:
    service = CardService(db_session)
    document = load_valid_document()
    document["cards"][0]["content"]["usages"][0]["example"]["highlights"][0]["surface"] = "错误"
    service.import_document(document, filename="invalid.json", allow_candidate=True)
    card = db_session.get(Card, document["cards"][0]["id"])
    for issue in card.issues:
        issue.resolved = True
    db_session.commit()

    with pytest.raises(PublishBlocked):
        service.publish(card.id)


def test_corrected_automatic_highlight_warning_is_resolved_but_other_model_warnings_remain(db_session) -> None:
    document = load_valid_document()
    card_payload = document["cards"][0]
    example = card_payload["content"]["usages"][0]["example"]
    example["highlights"] = []
    card_payload["review"] = {
        "status": "needs_review",
        "issues": ["highlight:grammar_highlight_ambiguous: 多个位置", "内容事实仍需确认"],
        "extraction_method": "mineru_text",
    }
    service = CardService(db_session)
    service.import_document(document, filename="review.json", allow_candidate=False)
    card = db_session.get(Card, card_payload["id"])
    draft = copy.deepcopy(card.draft_payload)
    draft["content"]["usages"][0]["example"]["highlights"] = [
        {"kind": "grammar", "group": 0, "start": 4, "end": 10, "surface": "甲斐があって"}
    ]

    service.save_draft(card.id, draft, expected_version=1)

    unresolved = service.cards.unresolved_blocking_issues(card.id)
    assert [(item.issue_type, item.message) for item in unresolved] == [("model_warning", "内容事实仍需确认")]


def test_duplicate_stable_id_creates_conflict_without_overwrite(db_session) -> None:
    service = CardService(db_session)
    original = load_valid_document()
    service.import_document(original, filename="first.json", allow_candidate=False)
    incoming = copy.deepcopy(original)
    incoming["cards"][0]["content"]["grammar"] = "被修改的新候选"

    result = service.import_document(incoming, filename="second.json", allow_candidate=False)

    card = db_session.get(Card, "card_a82f06c01931")
    conflict = db_session.scalar(select(ImportConflict))
    assert result.imported == 0
    assert result.conflicts == 1
    assert card.draft_payload["content"]["grammar"] == "～甲斐があって"
    assert conflict.incoming_payload["content"]["grammar"] == "被修改的新候选"


def test_draft_version_is_optimistic_and_valid_manual_edit_can_publish_directly(db_session) -> None:
    service = CardService(db_session)
    service.import_document(incomplete_scan_document(), filename="scan.json", allow_candidate=True)
    card_id = "card_a82f06c01931"
    draft = copy.deepcopy(db_session.get(Card, card_id).draft_payload)
    draft["content"]["grammar"] = "人工修改后的语法"
    draft["source"].update(level="N1", page=4, display="N1语法第4页")

    detail = service.save_draft(card_id, draft, expected_version=1)

    assert detail.version_number == 2
    assert detail.workflow_status == WorkflowStatus.HAS_ISSUES.value
    with pytest.raises(VersionConflict):
        service.save_draft(card_id, draft, expected_version=1)
    published = service.publish(card_id)

    assert published.workflow_status == WorkflowStatus.PUBLISHED.value
    assert published.published_payload["content"]["grammar"] == "人工修改后的语法"
    assert published.issues == []


def test_usage_split_inherits_batch_versions_actions_and_preserves_published_snapshot(db_session) -> None:
    service = CardService(db_session)
    service.import_document(load_valid_document(), filename="lesson12.json", allow_candidate=False)
    original = db_session.get(Card, "card_a82f06c01931")
    published = service.publish(original.id)
    published_snapshot = copy.deepcopy(published.published_payload)
    usages = copy.deepcopy(published.draft_payload["content"]["usages"])

    result = service.save_split_draft(
        original.id,
        SplitDraftUpdate(
            expected_version=published.version_number,
            source={**published.draft_payload["source"], "display": "人工修订来源"},
            cards=[
                UsageCardDraft(
                    usage_index=0,
                    grammar=published.draft_payload["content"]["grammar"],
                    reading=published.draft_payload["content"]["reading"],
                    variants=published.draft_payload["content"]["variants"],
                    usage=usages[0],
                ),
                UsageCardDraft(
                    usage_index=1,
                    grammar="～得ない",
                    reading="～えない",
                    variants=[],
                    usage=usages[1],
                ),
            ],
        ),
    )

    original = db_session.get(Card, original.id)
    created = db_session.get(Card, result["created_card_ids"][0])
    assert original.published_payload == published_snapshot
    assert created.published_payload is None
    assert created.import_batch_id == original.import_batch_id
    assert created.draft_payload["source"]["display"] == "人工修订来源"
    assert original.draft_payload["source"]["display"] == "人工修订来源"
    assert [(item.version_number, item.action) for item in original.versions][-1] == (3, "draft_split")
    assert [(item.version_number, item.action) for item in created.versions] == [(1, "usage_split")]


@pytest.mark.parametrize("edit_first", [False, True])
def test_usage_split_disambiguates_ids_when_original_canonical_identity_is_reused(db_session, edit_first) -> None:
    document = load_valid_document()
    card_payload = document["cards"][0]
    card_payload["id"] = build_card_id(card_payload["source"], card_payload["content"]["grammar"], card_payload["content"]["variants"])
    service = CardService(db_session)
    service.import_document(document, filename="canonical.json", allow_candidate=False)
    original = db_session.scalar(select(Card))
    content = original.draft_payload["content"]
    first_grammar = "～変更後" if edit_first else content["grammar"]
    second_reading = content["reading"] if edit_first else "～べつのよみ"

    result = service.save_split_draft(
        original.id,
        SplitDraftUpdate(
            expected_version=1,
            cards=[
                UsageCardDraft(usage_index=0, grammar=first_grammar, reading=content["reading"], variants=content["variants"], usage=content["usages"][0]),
                UsageCardDraft(usage_index=1, grammar=content["grammar"], reading=second_reading, variants=content["variants"], usage=content["usages"][1]),
            ],
        ),
    )

    assert len(result["created_card_ids"]) == 1
    assert result["created_card_ids"][0] != original.id
    assert db_session.get(Card, result["created_card_ids"][0]) is not None


def test_usage_split_does_not_copy_source_issues_fixed_in_same_request(db_session) -> None:
    service = CardService(db_session)
    service.import_document(incomplete_scan_document(), filename="scan.json", allow_candidate=True)
    original = db_session.get(Card, "card_a82f06c01931")
    content = original.draft_payload["content"]
    source = {**original.draft_payload["source"], "level": "N1", "page": 12}

    result = service.save_split_draft(
        original.id,
        SplitDraftUpdate(
            expected_version=1,
            source=source,
            cards=[
                UsageCardDraft(usage_index=0, grammar=content["grammar"], reading=content["reading"], variants=content["variants"], usage=content["usages"][0]),
                UsageCardDraft(usage_index=1, grammar="～得ない", reading="～えない", variants=[], usage=content["usages"][1]),
            ],
        ),
    )

    created = db_session.get(Card, result["created_card_ids"][0])
    assert {issue.issue_type for issue in created.issues if not issue.resolved}.isdisjoint({"level_missing", "printed_page_missing"})


def test_json_import_endpoint_accepts_valid_file_and_rejects_non_json(runtime_root: Path) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        accepted = client.post(
            "/api/imports/json",
            files={"file": ("lesson.json", json.dumps(load_valid_document()).encode("utf-8"), "application/json")},
            data={"allow_candidate": "false"},
        )
        rejected = client.post(
            "/api/imports/json",
            files={"file": ("lesson.txt", b"not-json", "text/plain")},
            data={"allow_candidate": "false"},
        )

    assert accepted.status_code == 200
    assert accepted.json()["imported"] == 1
    assert accepted.json()["issues"] == 0
    assert accepted.json()["conflicts"] == 0
    assert accepted.json()["batch_id"] > 0
    assert rejected.status_code == 415
