import csv
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator

from omedetou_cards.finalize import finalize_document
from omedetou_cards.schema import load_schema
from omedetou_cards.source import build_source


NUMBERING = re.compile(r"^\s*(?:[0-9０-９]+|[①②③④⑤⑥⑦⑧⑨⑩])\s*[、．.：:)）]\s*")
LEVELS = {"N1", "N2", "N3", "N4", "N5"}
PAGE_STATUSES = {"detected", "inferred", "unresolved", "confirmed"}
SOURCE_CONTEXT_KEYS = {"level", "pdf_page", "printed_page", "page_image_ref", "page_detection"}


@dataclass(frozen=True)
class ResolvedCardContext:
    level: str
    pdf_page: int
    printed_page: int | None
    page_image_ref: str | None
    detection_status: str
    detection_issues: tuple[str, ...]
    source_block_index: int
    supporting_block_indexes: tuple[int, ...]


def validate_envelope_1_1(envelope: dict) -> dict:
    if envelope.get("envelope_version") != "1.1":
        raise ValueError("仅支持 ExtractionEnvelope 1.1；请先迁移旧版中间 JSON")
    document = envelope.get("document")
    if not isinstance(document, dict) or document.get("type") not in {"ordinary_pdf", "scanned_pdf", "xmind"}:
        raise ValueError("document.type 必须是 ordinary_pdf、scanned_pdf 或 xmind")
    blocks = envelope.get("blocks")
    if not isinstance(blocks, list):
        raise ValueError("blocks 必须是数组")
    for index, block in enumerate(blocks):
        if not isinstance(block, dict):
            raise ValueError(f"第 {index} 个块必须是对象")
        for key in ("kind", "text", "path", "source_context"):
            if key not in block:
                raise ValueError(f"第 {index} 个块缺少 {key}")
        context = block["source_context"]
        if not isinstance(context, dict):
            raise ValueError(f"第 {index} 个块的 source_context 必须是对象")
        missing = SOURCE_CONTEXT_KEYS - set(context)
        if missing:
            raise ValueError(f"第 {index} 个块缺少 source_context.{sorted(missing)[0]}")
        if document["type"] == "scanned_pdf":
            if context["level"] not in LEVELS:
                raise ValueError(f"第 {index} 个块的 level 必须是 N1-N5")
            for key in ("pdf_page", "printed_page"):
                value = context[key]
                if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 1):
                    raise ValueError(f"第 {index} 个块的 {key} 必须是正整数或 null")
            detection = context["page_detection"]
            if not isinstance(detection, dict) or detection.get("status") not in PAGE_STATUSES:
                raise ValueError(f"第 {index} 个块的 page_detection.status 无效")
    return envelope


def resolve_card_context(model_card: dict, envelope: dict) -> ResolvedCardContext:
    validate_envelope_1_1(envelope)
    blocks = envelope["blocks"]
    index = model_card.get("source_block_index")
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(blocks):
        raise ValueError(f"source_block_index 无效: {index!r}")
    supporting = model_card.get("supporting_block_indexes") or []
    if not isinstance(supporting, list):
        raise ValueError("supporting_block_indexes 必须是数组")
    unique_supporting = []
    for supporting_index in supporting:
        if not isinstance(supporting_index, int) or isinstance(supporting_index, bool) or not 0 <= supporting_index < len(blocks):
            raise ValueError(f"supporting_block_indexes 包含无效索引: {supporting_index!r}")
        if supporting_index != index and supporting_index not in unique_supporting:
            unique_supporting.append(supporting_index)
    source_context = blocks[index]["source_context"]
    detection = source_context["page_detection"]
    return ResolvedCardContext(
        level=source_context["level"],
        pdf_page=source_context["pdf_page"],
        printed_page=source_context["printed_page"],
        page_image_ref=source_context["page_image_ref"],
        detection_status=detection["status"],
        detection_issues=tuple(detection.get("issues") or []),
        source_block_index=index,
        supporting_block_indexes=tuple(unique_supporting),
    )


def partition_scanned_candidate(candidate: dict, envelope: dict) -> tuple[dict, dict]:
    validate_envelope_1_1(envelope)
    formal = {"chunk_id": candidate.get("chunk_id", "chunk_0001"), "cards": []}
    review = {
        "candidate_version": "1.0",
        "document": envelope["document"],
        "cards": [],
    }
    for raw_card in candidate.get("cards", []):
        card = json.loads(json.dumps(raw_card, ensure_ascii=False))
        context = resolve_card_context(card, envelope)
        card.pop("source", None)
        card.pop("source_block_index", None)
        card.pop("supporting_block_indexes", None)
        issues = list(card.setdefault("review", {}).get("issues") or [])
        issues.extend(context.detection_issues)
        if context.detection_status == "inferred":
            issues.append("教材印刷页码由相邻页面连续性推断，需人工确认")
        source = None
        if context.printed_page is not None:
            source = build_source(
                "scanned_pdf", envelope["document"]["title"], level=context.level,
                volume=None, lesson=None, page=context.printed_page,
            )
        else:
            source = {
                "display": None, "document_title": envelope["document"]["title"],
                "document_type": "scanned_pdf", "level": context.level,
                "volume": None, "lesson": None, "page": None,
            }
        card["source"] = source
        issues = list(dict.fromkeys(issues))
        card["review"]["issues"] = issues
        if issues:
            card["review"]["status"] = "needs_review"
        audit = {
            "source_block_index": context.source_block_index,
            "supporting_block_indexes": list(context.supporting_block_indexes),
            "pdf_page": context.pdf_page,
            "printed_page": context.printed_page,
            "page_image_ref": context.page_image_ref,
            "page_detection_status": context.detection_status,
            "content_fingerprint": envelope["document"].get("content_fingerprint"),
        }
        if context.detection_status == "unresolved" or context.printed_page is None:
            card["review"]["status"] = "needs_review"
            if "教材印刷页码未识别，不能进入正式卡片" not in card["review"]["issues"]:
                card["review"]["issues"].append("教材印刷页码未识别，不能进入正式卡片")
            card["audit"] = audit
            review["cards"].append(card)
        else:
            formal["cards"].append(card)
    return formal, review


def clean_display_text(value):
    if value is None:
        return None
    text = NUMBERING.sub("", str(value).strip())
    if len(text) >= 2 and text[0] in "(（" and text[-1] in ")）":
        text = text[1:-1].strip()
    return text or None


def extract_json(raw: str) -> dict:
    if "</think>" in raw:
        raw = raw.split("</think>", 1)[1]
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Dify output contains no JSON object")
    return json.loads(raw[start : end + 1])


def first_example_text(value):
    if value is None:
        return None, False
    lines = [line.strip() for line in str(value).splitlines() if line.strip()]
    if not lines:
        return None, False
    return clean_display_text(lines[0]), len(lines) > 1


def normalize_candidate(candidate: dict) -> dict:
    for card in candidate.get("cards", []):
        content = card.get("content", {})
        content["grammar"] = clean_display_text(content.get("grammar"))
        content["variants"] = [clean_display_text(item) for item in content.get("variants", []) if clean_display_text(item)]
        review = card.setdefault("review", {})
        issues = [
            issue for issue in (review.get("issues") or [])
            if not re.search(r"(原文|原资料).*两个例句.*(合并|example)", issue)
        ]
        if review.get("status") == "approved":
            review["status"] = "ready"

        for usage in content.get("usages", []):
            usage["meaning"] = clean_display_text(usage.get("meaning"))
            usage["connection"] = clean_display_text(usage.get("connection"))
            usage["collocations"] = [clean_display_text(item) for item in usage.get("collocations", []) if clean_display_text(item)]
            example = usage.get("example")
            if isinstance(example, list):
                example = example[0] if example else {"ja": None, "zh": None}
            if not isinstance(example, dict):
                example = {"ja": None, "zh": None}
            ja, ja_many = first_example_text(example.get("ja"))
            zh, zh_many = first_example_text(example.get("zh"))
            grammar_matches = example.get("grammar_matches")
            if not isinstance(grammar_matches, list):
                grammar_matches = []
            usage["example"] = {"ja": ja, "zh": zh, "grammar_matches": grammar_matches}

            notes = usage.get("notes")
            if isinstance(notes, list):
                kept = [str(item).strip() for item in notes if item and not re.match(r"^例句[②2]", str(item).strip())]
                usage["notes"] = "\n".join(kept) or None
            usage["notes"] = clean_display_text(usage.get("notes"))

        if review.get("status") == "needs_review" and not issues:
            review["status"] = "ready"
        review["issues"] = list(dict.fromkeys(issues))
    return candidate


def normalize_sources(candidate: dict, document: dict) -> dict:
    for card in candidate.get("cards", []):
        source = card.setdefault("source", {})
        source["document_title"] = document["title"]
        source["document_type"] = document["type"]
    return candidate


def validate(document: dict):
    errors = sorted(
        Draft202012Validator(
            load_schema(document.get("schema_version")),
            format_checker=Draft202012Validator.FORMAT_CHECKER,
        ).iter_errors(document),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        details = "\n".join(f"{list(error.absolute_path)}: {error.message}" for error in errors[:20])
        raise ValueError(f"schema validation failed:\n{details}")


def build_combined_document(documents: list[dict], cards: list[dict], generated_at: str) -> dict:
    unique_documents = {(item["title"], item["type"]) for item in documents}
    if len(unique_documents) == 1:
        title, document_type = next(iter(unique_documents))
    else:
        title, document_type = "第三册第10、11、12、14、15、16课语法", "ordinary_pdf"
    return {
        "schema_version": "1.1",
        "generated_at": generated_at,
        "document": {"title": title, "type": document_type},
        "cards": sorted(cards, key=lambda card: card["id"]),
    }


def export_candidate_preview(csv_path: Path, output_path: Path) -> None:
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1:
        raise ValueError("candidate preview requires exactly one Dify run")
    candidate = normalize_candidate(extract_json(rows[0]["candidate"]))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_scanned_result(csv_path: Path, envelope_path: Path, final_path: Path, candidate_path: Path) -> dict:
    envelope = validate_envelope_1_1(json.loads(envelope_path.read_text(encoding="utf-8")))
    if envelope["document"]["type"] != "scanned_pdf":
        raise ValueError("--scanned-envelope-run 只接受 scanned_pdf 中间包")
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1:
        raise ValueError("scanned export requires exactly one Dify run")
    candidate = normalize_candidate(extract_json(rows[0]["candidate"]))
    formal, review = partition_scanned_candidate(candidate, envelope)
    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    document_identity = {"title": envelope["document"]["title"], "type": "scanned_pdf"}
    final_document, _ = finalize_document(document_identity, [formal], generated_at)
    if final_document["cards"]:
        validate(final_document)
        final_path.parent.mkdir(parents=True, exist_ok=True)
        final_path.write_text(json.dumps(final_document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if review["cards"]:
        candidate_path.parent.mkdir(parents=True, exist_ok=True)
        candidate_path.write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"formal_cards": len(final_document["cards"]), "review_candidates": len(review["cards"])}


def main(csv_path: Path, intermediate_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    combined_cards = []
    documents = []
    summaries = []

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    for row in rows:
        stem = Path(row["filename"]).stem
        intermediate_path = intermediate_dir / f"{stem}.json"
        envelope = json.loads(intermediate_path.read_text(encoding="utf-8"))
        documents.append(envelope["document"])
        candidate = normalize_candidate(extract_json(row["candidate"]))
        normalize_sources(candidate, envelope["document"])
        document, stats = finalize_document(envelope["document"], [candidate], generated_at)
        validate(document)
        destination = output_dir / f"{stem}-最终.json"
        destination.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        combined_cards.extend(document["cards"])
        summaries.append({"lesson": stem, "cards": stats["card_count"], "reviews": stats["review_count"]})

    combined = build_combined_document(documents, combined_cards, generated_at)
    validate(combined)
    combined_name = "第三册首批语法-最终合集.json" if len(documents) > 1 else f"{documents[0]['title']}-最终合集.json"
    combined_path = output_dir / combined_name
    combined_path.write_text(json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"lessons": summaries, "combined_cards": len(combined_cards), "combined": str(combined_path)}, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--candidate-preview":
        export_candidate_preview(Path(sys.argv[2]), Path(sys.argv[3]))
    elif len(sys.argv) == 6 and sys.argv[1] == "--scanned-envelope-run":
        print(json.dumps(export_scanned_result(
            Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5])
        ), ensure_ascii=False))
    else:
        main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
