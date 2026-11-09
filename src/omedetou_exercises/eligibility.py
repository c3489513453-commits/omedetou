from __future__ import annotations

from dataclasses import dataclass

from omedetou_cards.highlights import validate_highlights

from .fingerprints import SourceFingerprintSet, fingerprint_source


@dataclass(frozen=True)
class EligibilityResult:
    eligible: bool
    issues: tuple[str, ...] = ()


def eligible_usage(card, usage_index: int) -> EligibilityResult:
    if card.published_payload is None:
        return EligibilityResult(False, ("card_not_published",))
    usages = card.published_payload.get("content", {}).get("usages", [])
    if usage_index < 0 or usage_index >= len(usages):
        return EligibilityResult(False, ("usage_missing",))
    usage = usages[usage_index]
    connection = usage.get("connection")
    if not isinstance(connection, str) or not connection.strip():
        return EligibilityResult(False, ("connection_empty",))
    example = usage.get("example") or {}
    japanese = example.get("ja")
    if not isinstance(japanese, str) or not japanese.strip():
        return EligibilityResult(False, ("example_empty",))
    issues = validate_highlights(japanese, example.get("highlights"), require_match=True)
    if issues:
        return EligibilityResult(False, tuple(issue.code for issue in issues))
    return EligibilityResult(True)


def match_usage(source: SourceFingerprintSet, card: dict) -> tuple[int, ...]:
    return tuple(
        index
        for index in range(len(card.get("content", {}).get("usages", [])))
        if fingerprint_source(card, index) == source
    )
