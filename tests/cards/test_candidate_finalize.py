import copy
import json

from omedetou_cards.candidate import check_candidate
from omedetou_cards.finalize import finalize_document
from omedetou_cards.schema import validate_document


def candidate():
    return {
        "chunk_id": "chunk_0001",
        "cards": [{
            "content": {"grammar": "～わけではない", "variants": [], "usages": [{
                "meaning": "并不是……", "connection": None, "collocations": [],
                "example": {"ja": None, "zh": None, "grammar_matches": []}, "notes": None,
            }]},
            "source": {"display": "第三册12课重点语法", "document_title": "第三册12课重点语法", "document_type": "ordinary_pdf", "level": None, "volume": "第三册", "lesson": "第12课", "page": None},
            "review": {"status": "ready", "issues": [], "extraction_method": "mineru_text"},
        }],
    }


def test_candidate_rejects_wrappers_ids_and_wrong_chunk():
    parsed, errors = check_candidate("```json\n{}\n```", "chunk_0001")
    assert parsed is None and errors[0].path == "$"
    data = candidate()
    data["chunk_id"] = "chunk_9999"
    data["cards"][0]["id"] = "card_forbidden"
    _, errors = check_candidate(json.dumps(data), "chunk_0001")
    assert {error.path for error in errors} >= {"chunk_id", "cards[0]"}


def test_finalize_merges_duplicates_marks_conflicts_and_validates_schema():
    first = candidate()
    duplicate = copy.deepcopy(first)
    duplicate["chunk_id"] = "chunk_0002"
    conflict = copy.deepcopy(first)
    conflict["chunk_id"] = "chunk_0003"
    conflict["cards"][0]["content"]["usages"][0]["meaning"] = "不同含义"

    document, stats = finalize_document(
        {"title": "第三册12课重点语法", "type": "ordinary_pdf"},
        [first, duplicate, conflict],
        "2026-10-03T12:00:00+08:00",
    )

    validate_document(document)
    assert document["schema_version"] == "1.2"
    assert len(document["cards"]) == 1
    assert document["cards"][0]["id"].startswith("card_")
    assert document["cards"][0]["content"]["reading"] == "～わけではない"
    assert document["cards"][0]["content"]["usages"][0]["example"]["reading"] is None
    assert document["cards"][0]["content"]["usages"][0]["example"]["highlights"] == []
    assert document["cards"][0]["review"]["status"] == "needs_review"
    assert stats["duplicate_merged"] == 1
    assert stats["conflict_count"] == 1


def test_finalize_marks_unreliable_reading_for_review_without_dropping_card():
    source = candidate()
    source["cards"][0]["content"]["grammar"] = "～かい�がある"

    document, stats = finalize_document(
        {"title": "OCR 资料", "type": "ordinary_pdf"},
        [source],
        "2026-10-03T12:00:00+08:00",
    )

    assert len(document["cards"]) == 1
    assert document["cards"][0]["content"]["reading"] == "～かい�がある"
    assert document["cards"][0]["review"]["status"] == "needs_review"
    assert any("OCR" in issue for issue in document["cards"][0]["review"]["issues"])
    assert stats["reading_review_count"] == 1


def test_finalize_resolves_matches_and_removes_candidate_only_field():
    source = candidate()
    example = source["cards"][0]["content"]["usages"][0]["example"]
    example.update({"ja": "これしか方法がない。", "zh": "只有这个办法。", "grammar_matches": [{"surfaces": ["しか", "ない"]}]})

    document, stats = finalize_document(
        {"title": "高亮资料", "type": "ordinary_pdf"}, [source], "2026-10-04T12:00:00+08:00"
    )

    final_example = document["cards"][0]["content"]["usages"][0]["example"]
    assert "grammar_matches" not in final_example
    assert final_example["highlights"] == [
        {"kind": "grammar", "group": 0, "start": 2, "end": 4, "surface": "しか"},
        {"kind": "grammar", "group": 0, "start": 7, "end": 9, "surface": "ない"},
    ]
    assert stats["highlight_review_count"] == 0


def test_finalize_blocks_ambiguous_matches_without_partial_ranges():
    source = candidate()
    example = source["cards"][0]["content"]["usages"][0]["example"]
    example.update({"ja": "これしかなく、今しかない。", "zh": None, "grammar_matches": [{"surfaces": ["しか"]}]})

    document, stats = finalize_document(
        {"title": "曖昧资料", "type": "ordinary_pdf"}, [source], "2026-10-04T12:00:00+08:00"
    )

    card = document["cards"][0]
    assert card["content"]["usages"][0]["example"]["highlights"] == []
    assert card["review"]["status"] == "needs_review"
    assert any("grammar_highlight_ambiguous" in issue for issue in card["review"]["issues"])
    assert stats["highlight_review_count"] == 1
