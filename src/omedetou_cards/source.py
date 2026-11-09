DOCUMENT_TYPES = {"ordinary_pdf", "scanned_pdf", "xmind"}
LEVELS = {"N1", "N2", "N3", "N4", "N5"}


def build_source(document_type: str, document_title: str, *, level, volume, lesson, page) -> dict:
    if document_type not in DOCUMENT_TYPES:
        raise ValueError(f"Unsupported document type: {document_type}")
    if not document_title or not document_title.strip():
        raise ValueError("document_title is required")

    if document_type == "scanned_pdf":
        if level not in LEVELS:
            raise ValueError("Scanned PDFs require level N1-N5")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            raise ValueError("Scanned PDFs require a positive printed book page")
        display = f"{level}语法第{page}页"
    elif document_type == "xmind":
        if not volume or not lesson:
            raise ValueError("XMind sources require volume and lesson")
        display = f"{volume} {lesson}"
    else:
        display = document_title.strip()

    return {
        "display": display,
        "document_title": document_title.strip(),
        "document_type": document_type,
        "level": level,
        "volume": volume,
        "lesson": lesson,
        "page": page,
    }
