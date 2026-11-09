import re

from .envelope import ExtractionBlock, ExtractionEnvelope


METHODS = {"mineru_text", "mineru_ocr"}
DATA_IMAGE = re.compile(r"!?\[[^\]]*\]\(data:image/[^)]*\)", re.IGNORECASE)


def prepare_mineru_markdown(markdown: str, document: dict, extraction_method: str) -> ExtractionEnvelope:
    if extraction_method not in METHODS:
        raise ValueError(f"Unsupported extraction method: {extraction_method}")

    lines = markdown.splitlines()
    cleaned: list[str] = []
    warnings: list[str] = []
    removed_table = False
    for line in lines:
        if DATA_IMAGE.search(line):
            continue
        if line.lstrip().startswith("|") and line.rstrip().endswith("|"):
            removed_table = True
            continue
        if removed_table and line.strip() and not line.lstrip().startswith("#"):
            warnings.append("表格后存在可能与语法有关的文字，请复核。")
            removed_table = False
        cleaned.append(line.rstrip())

    blocks: list[ExtractionBlock] = []
    current: list[str] = []
    current_path: list[str] = []
    headings: list[str] = []

    def flush() -> None:
        text = "\n".join(current).strip()
        if text:
            blocks.append(ExtractionBlock("markdown_section", text, current_path.copy()))

    for line in cleaned:
        match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if match:
            flush()
            current.clear()
            level = len(match.group(1))
            title = match.group(2).strip()
            headings[:] = headings[: level - 1]
            headings.append(title)
            current_path = headings.copy()
            current.append(line)
        else:
            current.append(line)
    flush()
    return ExtractionEnvelope(document, extraction_method, blocks, list(dict.fromkeys(warnings)))
