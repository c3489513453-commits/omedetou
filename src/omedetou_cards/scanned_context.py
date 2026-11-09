import copy
from dataclasses import dataclass

from .source import build_source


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
    context = blocks[index]["source_context"]
    detection = context["page_detection"]
    return ResolvedCardContext(
        context["level"], context["pdf_page"], context["printed_page"], context["page_image_ref"],
        detection["status"], tuple(detection.get("issues") or []), index, tuple(unique_supporting),
    )


def partition_scanned_candidate(candidate: dict, envelope: dict) -> tuple[dict, dict]:
    validate_envelope_1_1(envelope)
    formal = {"chunk_id": candidate.get("chunk_id", "chunk_0001"), "cards": []}
    review = {"candidate_version": "1.0", "document": envelope["document"], "cards": []}
    for raw_card in candidate.get("cards", []):
        card = copy.deepcopy(raw_card)
        context = resolve_card_context(card, envelope)
        card.pop("source", None)
        card.pop("source_block_index", None)
        card.pop("supporting_block_indexes", None)
        issues = list(card.setdefault("review", {}).get("issues") or []) + list(context.detection_issues)
        if context.detection_status == "inferred":
            issues.append("教材印刷页码由相邻页面连续性推断，需人工确认")
        if context.printed_page is not None:
            source = build_source("scanned_pdf", envelope["document"]["title"], level=context.level, volume=None, lesson=None, page=context.printed_page)
        else:
            source = {"display": None, "document_title": envelope["document"]["title"], "document_type": "scanned_pdf", "level": context.level, "volume": None, "lesson": None, "page": None}
        card["source"] = source
        card["review"]["issues"] = list(dict.fromkeys(issues))
        if card["review"]["issues"]:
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
            issue = "教材印刷页码未识别，不能进入正式卡片"
            if issue not in card["review"]["issues"]:
                card["review"]["issues"].append(issue)
            card["audit"] = audit
            review["cards"].append(card)
        else:
            formal["cards"].append(card)
    return formal, review
