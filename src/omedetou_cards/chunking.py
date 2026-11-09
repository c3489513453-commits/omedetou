import re

from .workflow_models import WorkflowChunk


SUPPORTED_TYPES = {"ordinary_pdf"}
SUPPORTED_METHODS = {"mineru_text", "mineru_ocr"}


def _split_body(body: str, available: int) -> list[str]:
    if len(body) <= available:
        return [body]
    pieces = [piece for piece in re.split(r"(?<=[。！？!?])|\n\n+|\n", body) if piece]
    result: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) > available:
            result.append(current)
            current = ""
        while len(piece) > available:
            if current:
                result.append(current)
                current = ""
            result.append(piece[:available])
            piece = piece[available:]
        current += piece
    if current:
        result.append(current)
    return result


def prepare_chunks(envelope: dict, max_chars: int) -> tuple[dict, list[WorkflowChunk]]:
    if max_chars < 20:
        raise ValueError("max_chars must be at least 20")
    if envelope.get("envelope_version") != "1.0":
        raise ValueError("Unsupported envelope_version")
    document = envelope.get("document")
    if not isinstance(document, dict) or not document.get("title"):
        raise ValueError("document metadata is required")
    if document.get("type") not in SUPPORTED_TYPES:
        raise ValueError("Unsupported document.type")
    method = envelope.get("extraction_method")
    if method not in SUPPORTED_METHODS:
        raise ValueError("Unsupported extraction_method")
    blocks = envelope.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks must not be empty")

    pending: list[tuple[str, dict, list[str]]] = []
    for block in blocks:
        text = block.get("text") if isinstance(block, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError("blocks must contain non-empty text")
        path = block.get("path") if isinstance(block.get("path"), list) else []
        heading_match = re.match(r"^(#{1,6}\s+[^\n]+)\n?(.*)$", text.strip(), re.DOTALL)
        heading = heading_match.group(1) if heading_match else (f"# {path[-1]}" if path else "# 语法段落")
        body = heading_match.group(2) if heading_match else text.strip()
        available = max(1, max_chars - len(heading) - 1)
        source = {
            "document_title": document["title"],
            "document_type": document["type"],
            "extraction_method": method,
            "path": path,
        }
        warnings = list(dict.fromkeys(envelope.get("warnings", []) + block.get("warnings", [])))
        for part in _split_body(body, available):
            pending.append((f"{heading}\n{part}", source, warnings))

    chunks = [
        WorkflowChunk(f"chunk_{index:04d}", index, source, text, warnings)
        for index, (text, source, warnings) in enumerate(pending, start=1)
    ]
    return document.copy(), chunks
