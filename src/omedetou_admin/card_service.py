from __future__ import annotations

import copy
import hashlib
from datetime import datetime

from jsonschema import Draft202012Validator, ValidationError
from sqlalchemy.orm import Session

from omedetou_cards.schema import load_schema, validate_document
from omedetou_cards.ids import build_card_id
from omedetou_cards.highlights import validate_highlights

from .models import Card, CardVersion, ImportBatch, ImportConflict, ReviewIssue, WorkflowStatus
from .repositories import CardRepository
from .review_policy import advisory_issue, effective_card_status
from omedetou_cards.reading import example_reading_advisory
from .schemas import CardDetail, ImportResult, SplitDraftUpdate


class VersionConflict(Exception):
    pass


class PublishBlocked(Exception):
    pass


class CardSplitConflict(Exception):
    pass


def _split_card_id(base_id: str, reading: str) -> str:
    canonical = f"{base_id}\0{reading.strip()}"
    return f"card_{hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:12]}"


def _detail(card: Card) -> CardDetail:
    return CardDetail(
        id=card.id,
        workflow_status=effective_card_status(card).value,
        version_number=card.version_number,
        draft_payload=copy.deepcopy(card.draft_payload),
        published_payload=copy.deepcopy(card.published_payload),
        issues=[{"type": issue.issue_type, "message": issue.message, "blocking": issue.blocking and not advisory_issue(issue)} for issue in card.issues if not issue.resolved],
    )


def _candidate_issues(document: dict, card: dict) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    version = document.get("schema_version", "1.0")
    validator = Draft202012Validator(load_schema(version), format_checker=Draft202012Validator.FORMAT_CHECKER)
    scoped_document = {**document, "cards": [card]}
    for error in validator.iter_errors(scoped_document):
        path = list(error.absolute_path)
        if path[-2:] == ["source", "level"] or "level" in path and card["source"].get("level") is None:
            item = ("level_missing", "扫描教材的 N 等级待确认")
        elif path[-2:] == ["source", "page"] or "page" in path and card["source"].get("page") is None:
            item = ("printed_page_missing", "教材印刷页码待确认")
        else:
            item = ("schema_invalid", error.message)
        if item not in issues:
            issues.append(item)
    for message in card.get("review", {}).get("issues", []):
        item = _declared_review_issue(message)
        if item not in issues:
            issues.append(item)
    return issues


def _reading_issues(card: dict) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    content = card.get("content") or {}
    reading = content.get("reading")
    if not isinstance(reading, str) or not reading.strip():
        issues.append(("grammar_reading_missing", "语法标题 reading 缺失"))
    for index, usage in enumerate(content.get("usages") or []):
        example = usage.get("example") or {}
        japanese = example.get("ja")
        example_reading = example.get("reading")
        if japanese is None and example_reading is not None:
            issues.append(("example_reading_invalid", f"用法 {index + 1} 没有日文例句，reading 必须为 null"))
        elif example_reading is not None and not isinstance(example_reading,str):
            issues.append(("example_reading_invalid", f"用法 {index + 1} 的例句 reading 必须为文字或 null"))
    return issues


def _declared_review_issue(message: object) -> tuple[str, str]:
    text = str(message)
    if text.startswith("highlight:grammar_highlight_"):
        parts = text.split(":", 2)
        if len(parts) == 3 and parts[1] in _HIGHLIGHT_ISSUE_TYPES:
            return parts[1], parts[2].strip()
    return "model_warning", text


def _normalize_highlight_draft(card: dict) -> tuple[dict, list[tuple[str, str]]]:
    normalized = copy.deepcopy(card)
    issues: list[tuple[str, str]] = []
    for index, usage in enumerate(normalized.get("content", {}).get("usages") or []):
        example = usage.get("example") or {}
        if "highlights" not in example:
            example["highlights"] = []
            if isinstance(example.get("ja"), str) and example["ja"].strip():
                issues.append(("grammar_highlight_legacy_missing", f"用法 {index + 1} 的旧数据缺少语法高亮，请人工确认"))
    return normalized, issues


def _highlight_issues(card: dict) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    for index, usage in enumerate(card.get("content", {}).get("usages") or []):
        example = usage.get("example") or {}
        japanese = example.get("ja")
        for issue in validate_highlights(
            japanese,
            example.get("highlights"),
            require_match=isinstance(japanese, str) and bool(japanese.strip()),
        ):
            item = (issue.code, f"用法 {index + 1}: {issue.message}")
            if item not in issues:
                issues.append(item)
    return issues


_HIGHLIGHT_ISSUE_TYPES = {
    "grammar_highlight_matches_missing",
    "grammar_highlight_surface_missing",
    "grammar_highlight_ambiguous",
    "grammar_highlight_order_invalid",
    "grammar_highlight_overlap",
    "grammar_highlight_range_invalid",
    "grammar_highlight_surface_mismatch",
    "grammar_highlight_legacy_missing",
    "grammar_highlight_untrusted_model_output",
}


class CardService:
    def __init__(self, session: Session):
        self.session = session
        self.cards = CardRepository(session)

    def import_document(
        self,
        document: dict,
        *,
        filename: str,
        allow_candidate: bool,
        source_file_id: int | None = None,
        import_batch_id: int | None = None,
        commit: bool = True,
    ) -> ImportResult:
        if import_batch_id is None:
            batch = ImportBatch(filename=filename, kind="json", source_file_id=source_file_id)
            self.session.add(batch)
            self.session.flush()
            import_batch_id = batch.id
        if not allow_candidate:
            validate_document(document)

        imported = conflicts = issue_count = 0
        for raw_incoming in document.get("cards", []):
            original = copy.deepcopy(raw_incoming)
            incoming = copy.deepcopy(raw_incoming)
            if not incoming.get("id"):
                content = incoming.get("content", {})
                incoming["id"] = build_card_id(
                    incoming.get("source", {}),
                    content.get("grammar") or "未命名语法",
                    content.get("variants") or [],
                )
                original["id"] = incoming["id"]
            existing = self.cards.get(incoming["id"])
            if existing is not None:
                self.session.add(
                    ImportConflict(
                        card_id=existing.id,
                        incoming_payload=copy.deepcopy(incoming),
                        existing_version=existing.version_number,
                    )
                )
                conflicts += 1
                continue

            if allow_candidate:
                found_issues = _candidate_issues(document, original)
            else:
                found_issues = [_declared_review_issue(message) for message in original.get("review", {}).get("issues", [])]
            incoming, legacy_highlight_issues = _normalize_highlight_draft(incoming)
            semantic_highlight_issues = _highlight_issues(incoming)
            if legacy_highlight_issues:
                semantic_highlight_issues = [
                    item for item in semantic_highlight_issues
                    if item[0] != "grammar_highlight_matches_missing"
                ]
            for item in legacy_highlight_issues + semantic_highlight_issues:
                if item not in found_issues:
                    found_issues.append(item)
            for item in _reading_issues(incoming):
                if item not in found_issues:
                    found_issues.append(item)
            blocking_found=[(kind,message) for kind,message in found_issues if kind!='example_reading_missing' and not(kind=='model_warning' and example_reading_advisory(message))]
            status = WorkflowStatus.HAS_ISSUES if blocking_found else WorkflowStatus.PENDING_REVIEW
            payload = copy.deepcopy(incoming)
            card = Card(
                id=incoming["id"],
                workflow_status=status,
                original_payload=copy.deepcopy(original),
                draft_payload=copy.deepcopy(payload),
                version_number=1,
                source_file_id=source_file_id,
                import_batch_id=import_batch_id,
            )
            card.versions.append(CardVersion(version_number=1, payload=copy.deepcopy(payload), action="import"))
            for issue_type, message in found_issues:
                card.issues.append(ReviewIssue(issue_type=issue_type, message=message, blocking=not (issue_type=='example_reading_missing' or issue_type=='model_warning' and example_reading_advisory(message))))
            self.session.add(card)
            imported += 1
            issue_count += len(blocking_found)

        if commit:
            self.session.commit()
        else:
            self.session.flush()
        return ImportResult(imported=imported, issues=issue_count, conflicts=conflicts, batch_id=import_batch_id)

    def save_draft(
        self,
        card_id: str,
        payload: dict,
        expected_version: int,
        *,
        action: str = "draft",
        commit: bool = True,
    ) -> CardDetail:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        if payload.get("id") != card_id:
            raise ValueError("Stable card ID cannot be changed")
        if card.version_number != expected_version:
            raise VersionConflict(f"Expected version {expected_version}, found {card.version_number}")

        card.version_number += 1
        card.draft_payload = copy.deepcopy(payload)
        source = payload.get("source", {})
        current_reading_issue_types = {issue_type for issue_type, _ in _reading_issues(payload)}
        current_highlight_issues = _highlight_issues(payload)
        current_highlight_issue_types = {issue_type for issue_type, _ in current_highlight_issues}
        for issue in card.issues:
            if issue.issue_type == "level_missing" and source.get("level"):
                issue.resolved = True
            if issue.issue_type == "printed_page_missing" and source.get("page") is not None:
                issue.resolved = True
            if issue.issue_type in {
                "grammar_reading_missing",
                "example_reading_missing",
                "example_reading_invalid",
            } and issue.issue_type not in current_reading_issue_types:
                issue.resolved = True
            if issue.issue_type in _HIGHLIGHT_ISSUE_TYPES and issue.issue_type not in current_highlight_issue_types:
                issue.resolved = True
        existing_highlight_types = {issue.issue_type for issue in card.issues if not issue.resolved}
        for issue_type, message in current_highlight_issues:
            if issue_type not in existing_highlight_types:
                card.issues.append(ReviewIssue(issue_type=issue_type, message=message, blocking=True))
        if card.published_payload is not None:
            card.workflow_status = WorkflowStatus.EDITED_PENDING_CONFIRMATION
        elif self.cards.unresolved_blocking_issues(card_id):
            card.workflow_status = WorkflowStatus.HAS_ISSUES
        else:
            card.workflow_status = WorkflowStatus.EDITED_PENDING_CONFIRMATION
        card.versions.append(
            CardVersion(version_number=card.version_number, payload=copy.deepcopy(payload), action=action)
        )
        if commit:self.session.commit()
        else:self.session.flush()
        return _detail(card)

    def save_split_draft(self, card_id: str, update: SplitDraftUpdate) -> dict:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        if card.version_number != update.expected_version:
            raise VersionConflict(f"Expected version {update.expected_version}, found {card.version_number}")

        current_usages = (card.draft_payload.get("content") or {}).get("usages") or []
        indexes = [item.usage_index for item in update.cards]
        if len(indexes) != len(set(indexes)) or any(index >= len(current_usages) for index in indexes):
            raise ValueError("用法索引必须唯一且属于当前卡片")

        groups: list[dict] = []
        group_by_key: dict[tuple, dict] = {}
        for item in update.cards:
            grammar = item.grammar.strip()
            reading = item.reading.strip()
            variants = list(dict.fromkeys(value.strip() for value in item.variants if value.strip()))
            if not grammar or not reading:
                raise ValueError("语法标题和 reading 不能为空")
            key = (grammar, reading, tuple(variants))
            group = group_by_key.get(key)
            if group is None:
                group = {"grammar": grammar, "reading": reading, "variants": variants, "usages": []}
                group_by_key[key] = group
                groups.append(group)
            group["usages"].append(copy.deepcopy(item.usage))

        source = copy.deepcopy(update.source if update.source is not None else card.draft_payload.get("source") or {})
        base_payload = copy.deepcopy(card.draft_payload)
        base_payload["source"] = copy.deepcopy(source)
        created: list[tuple[str, dict]] = []
        for group in groups[1:]:
            new_id = build_card_id(source, group["grammar"], group["variants"])
            if new_id == card_id or any(item[0] == new_id for item in created):
                new_id = _split_card_id(new_id, group["reading"])
            if new_id == card_id or self.cards.get(new_id) is not None or any(item[0] == new_id for item in created):
                raise CardSplitConflict(f"拆分卡片 ID 已存在：{new_id}")
            payload = copy.deepcopy(base_payload)
            payload["id"] = new_id
            payload["content"] = copy.deepcopy(group)
            created.append((new_id, payload))

        inherited_issues = [
            (issue.issue_type, issue.message, issue.blocking)
            for issue in card.issues
            if not issue.resolved and issue.issue_type in {"model_warning", "schema_invalid"}
        ]
        for new_id, payload in created:
            issue_rows = list(inherited_issues)
            payload_source = payload.get("source") or {}
            if any(issue.issue_type == "level_missing" and not issue.resolved for issue in card.issues) and not payload_source.get("level"):
                issue_rows.append(("level_missing", "扫描教材的 N 等级待确认", True))
            if any(issue.issue_type == "printed_page_missing" and not issue.resolved for issue in card.issues) and payload_source.get("page") is None:
                issue_rows.append(("printed_page_missing", "教材印刷页码待确认", True))
            for issue_type, message in _reading_issues(payload) + _highlight_issues(payload):
                if not any(existing[0] == issue_type and existing[1] == message for existing in issue_rows):
                    issue_rows.append((issue_type, message, True))
            new_card = Card(
                id=new_id,
                workflow_status=WorkflowStatus.HAS_ISSUES if issue_rows else WorkflowStatus.EDITED_PENDING_CONFIRMATION,
                original_payload=copy.deepcopy(payload),
                draft_payload=copy.deepcopy(payload),
                version_number=1,
                source_file_id=card.source_file_id,
                import_batch_id=card.import_batch_id,
            )
            new_card.versions.append(CardVersion(version_number=1, payload=copy.deepcopy(payload), action="usage_split"))
            for issue_type, message, blocking in issue_rows:
                new_card.issues.append(ReviewIssue(issue_type=issue_type, message=message, blocking=blocking))
            self.session.add(new_card)

        first_payload = copy.deepcopy(base_payload)
        first_payload["content"] = copy.deepcopy(groups[0])
        saved = self.save_draft(
            card_id,
            first_payload,
            update.expected_version,
            action="draft_split" if created else "draft",
        )
        return {
            "card": saved,
            "created_card_ids": [new_id for new_id, _ in created],
            "split_count": len(groups),
        }

    def publish(self, card_id: str, *, commit: bool = True) -> CardDetail:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        unresolved = self.cards.unresolved_blocking_issues(card_id)
        latest_action = max(card.versions, key=lambda version: version.version_number).action if card.versions else None
        if unresolved and latest_action not in {"draft", "draft_split"}:
            raise PublishBlocked("Review issues must be checked and saved before direct publication")
        payload = copy.deepcopy(card.draft_payload)
        payload["review"] = {
            **payload.get("review", {}),
            "status": "ready",
            "issues": [],
        }
        source = payload["source"]
        wrapper = {
            "schema_version": "1.2",
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "document": {"title": source["document_title"], "type": source["document_type"]},
            "cards": [payload],
        }
        try:
            highlight_issues = _highlight_issues(payload)
            if highlight_issues:
                raise PublishBlocked("Grammar highlight fields must be valid before publication")
            validate_document(wrapper)
        except PublishBlocked:
            raise
        except ValidationError as exc:
            raise PublishBlocked(str(exc)) from exc

        for issue in card.issues:
            issue.resolved = True
        card.version_number += 1
        card.draft_payload = copy.deepcopy(payload)
        card.published_payload = copy.deepcopy(payload)
        card.workflow_status = WorkflowStatus.PUBLISHED
        card.versions.append(
            CardVersion(version_number=card.version_number, payload=copy.deepcopy(payload), action="publish")
        )
        from .connection_repository import ConnectionCandidateRepository

        ConnectionCandidateRepository(self.session).sync_published_card(card)
        from .audio_assets import DEFAULT_AUDIO_PRESET, sync_published_audio_assets

        sync_published_audio_assets(self.session, card, DEFAULT_AUDIO_PRESET,reuse_compatible=True)
        if commit:self.session.commit()
        else:self.session.flush()
        return _detail(card)

    def restore_version(self, card_id: str, version: int) -> CardDetail:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        source = next((item for item in card.versions if item.version_number == version), None)
        if source is None:
            raise KeyError(version)
        return self.save_draft(card_id, copy.deepcopy(source.payload), card.version_number)

    def archive(self, card_id: str) -> CardDetail:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        card.version_number += 1
        card.workflow_status = WorkflowStatus.ARCHIVED
        card.versions.append(CardVersion(version_number=card.version_number, payload=copy.deepcopy(card.draft_payload), action="archive"))
        self.session.commit()
        return _detail(card)

    def complete_review(self, card_id: str, connection_choice: str = "only") -> CardDetail:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        if _reading_issues(card.draft_payload):
            raise PublishBlocked("Reading fields must be complete before review can be completed")
        if _highlight_issues(card.draft_payload):
            raise PublishBlocked("Grammar highlight fields must be valid before review can be completed")
        for issue in card.issues:
            issue.resolved = True
        card.version_number += 1
        card.workflow_status = WorkflowStatus.ARCHIVED
        card.versions.append(CardVersion(version_number=card.version_number, payload=copy.deepcopy(card.draft_payload), action="review_complete"))
        if connection_choice not in {"only", "add", "skip"}:
            raise ValueError("invalid connection exercise choice")
        self.session.commit()
        return _detail(card)

    def restore(self, card_id: str) -> CardDetail:
        card = self.cards.get(card_id)
        if card is None:
            raise KeyError(card_id)
        card.version_number += 1
        card.workflow_status = WorkflowStatus.PUBLISHED if card.published_payload else WorkflowStatus.PENDING_REVIEW
        card.versions.append(CardVersion(version_number=card.version_number, payload=copy.deepcopy(card.draft_payload), action="restore"))
        self.session.commit()
        return _detail(card)
