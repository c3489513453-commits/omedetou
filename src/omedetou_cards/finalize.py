import copy
import json
import re
import unicodedata

from .ids import build_card_id
from .highlights import enrich_card_highlights
from .reading import enrich_card_readings, example_reading_advisory


def _norm(value: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", value)).strip()


def _identity(card: dict) -> tuple:
    content, source = card["content"], card["source"]
    return (
        source["document_type"], source["document_title"], source.get("volume"),
        source.get("lesson"), source.get("page"), _norm(content["grammar"]),
        tuple(sorted({_norm(item) for item in content["variants"]})),
    )


def _canonical(card: dict) -> str:
    normalized = copy.deepcopy(card)
    normalized["content"]["variants"] = sorted(set(normalized["content"]["variants"]))
    return json.dumps(normalized, ensure_ascii=False, sort_keys=True)


def finalize_document(document: dict, candidates: list[dict], generated_at: str) -> tuple[dict, dict]:
    groups: dict[tuple, list[tuple[str, dict]]] = {}
    for candidate in candidates:
        for card in candidate["cards"]:
            groups.setdefault(_identity(card), []).append((candidate["chunk_id"], copy.deepcopy(card)))

    cards, duplicate_merged, conflict_count, reading_review_count, highlight_review_count = [], 0, 0, 0, 0
    for entries in groups.values():
        chunk_id, merged = entries[0]
        merged["content"]["variants"] = sorted(set(merged["content"]["variants"]))
        for other_chunk, other in entries[1:]:
            other["content"]["variants"] = sorted(set(other["content"]["variants"]))
            if _canonical(merged) == _canonical(other):
                duplicate_merged += 1
                continue
            first_meanings = [usage["meaning"] for usage in merged["content"]["usages"]]
            other_meanings = [usage["meaning"] for usage in other["content"]["usages"]]
            issue_field = "meaning" if first_meanings != other_meanings else "content"
            issue = f"{issue_field} 在 {chunk_id} 与 {other_chunk} 中存在冲突，请复核"
            merged["review"]["status"] = "needs_review"
            merged["review"]["issues"] = list(dict.fromkeys(merged["review"]["issues"] + [issue]))
            conflict_count += 1
        merged, highlight_issues = enrich_card_highlights(merged)
        if highlight_issues:
            merged["review"]["status"] = "needs_review"
            messages = [f"highlight:{issue.code}: {issue.message}" for issue in highlight_issues]
            merged["review"]["issues"] = list(dict.fromkeys(merged["review"].get("issues", []) + messages))
            highlight_review_count += 1
        merged, reading_issues = enrich_card_readings(merged)
        if reading_issues:
            messages = [f"reading:{issue.code}: {issue.message}" for issue in reading_issues]
            merged["review"]["issues"] = list(dict.fromkeys(merged["review"].get("issues", []) + messages))
            if any(not example_reading_advisory(message) for message in messages):
                merged["review"]["status"] = "needs_review"
                reading_review_count += 1
        if merged["review"].get("issues") and all(example_reading_advisory(message) for message in merged["review"]["issues"]):
            merged["review"]["status"] = "ready"
        merged["id"] = build_card_id(merged["source"], merged["content"]["grammar"], merged["content"]["variants"])
        cards.append(merged)

    cards.sort(key=lambda card: card["id"])
    review_items = [
        {"id": card["id"], "grammar": card["content"]["grammar"], "source_display": card["source"]["display"], "issues": card["review"]["issues"]}
        for card in cards if card["review"]["status"] == "needs_review"
    ]
    result = {"schema_version": "1.2", "generated_at": generated_at, "document": document, "cards": cards}
    stats = {"card_count": len(cards), "duplicate_merged": duplicate_merged, "conflict_count": conflict_count, "reading_review_count": reading_review_count, "highlight_review_count": highlight_review_count, "review_count": len(review_items), "review_items": review_items}
    return result, stats
