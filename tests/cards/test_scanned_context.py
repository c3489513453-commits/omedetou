from omedetou_cards.scanned_context import (
    partition_scanned_candidate,
    resolve_card_context,
    validate_envelope_1_1,
)


def envelope():
    contexts = [
        (79, 59, "detected", []),
        (80, 60, "inferred", ["由连续页推断"]),
        (81, None, "unresolved", ["未识别印刷页码"]),
    ]
    return {
        "envelope_version": "1.1",
        "document": {"title": "N2语法教材", "type": "scanned_pdf", "content_fingerprint": "abc"},
        "extraction_method": "mineru_ocr",
        "blocks": [{
            "kind": "markdown_section", "text": f"## ～例{index}", "path": [f"～例{index}"],
            "source_context": {
                "level": "N2", "pdf_page": pdf, "printed_page": printed,
                "page_image_ref": f"page-{pdf}.png",
                "page_detection": {"status": status, "raw_text": None, "confidence": None, "issues": issues},
            },
        } for index, (pdf, printed, status, issues) in enumerate(contexts)],
        "warnings": [],
    }


def card(grammar, block_index):
    return {
        "source_block_index": block_index,
        "supporting_block_indexes": [],
        "content": {"grammar": grammar, "variants": [], "usages": [{"meaning": "含义", "connection": None, "collocations": [], "example": {"ja": None, "zh": None}, "notes": None}]},
        "review": {"status": "ready", "issues": [], "extraction_method": "mineru_ocr"},
    }


def test_validate_and_resolve_use_authoritative_block_context():
    data = validate_envelope_1_1(envelope())
    resolved = resolve_card_context({"source_block_index": 0, "source": {"level": "N1", "page": 79}}, data)
    assert resolved.level == "N2"
    assert resolved.printed_page == 59
    assert resolved.pdf_page == 79


def test_inferred_stays_formal_but_unresolved_becomes_review_candidate():
    formal, review = partition_scanned_candidate(
        {"chunk_id": "chunk_0001", "cards": [card("～例A", 1), card("～例B", 2)]},
        envelope(),
    )

    inferred = formal["cards"][0]
    assert inferred["source"]["display"] == "N2语法第60页"
    assert inferred["source"]["page"] == 60
    assert inferred["review"]["status"] == "needs_review"
    assert any("推断" in issue for issue in inferred["review"]["issues"])
    unresolved = review["cards"][0]
    assert unresolved["source"]["page"] is None
    assert unresolved["audit"]["pdf_page"] == 81
