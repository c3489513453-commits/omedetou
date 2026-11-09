from dataclasses import asdict, dataclass, field


def empty_source_context() -> dict:
    return {
        "level": None,
        "pdf_page": None,
        "printed_page": None,
        "page_image_ref": None,
        "page_detection": None,
    }


@dataclass(frozen=True)
class ExtractionBlock:
    kind: str
    text: str
    path: list[str] = field(default_factory=list)
    source_context: dict = field(default_factory=empty_source_context)


@dataclass(frozen=True)
class ExtractionEnvelope:
    document: dict
    extraction_method: str
    blocks: list[ExtractionBlock]
    warnings: list[str] = field(default_factory=list)
    envelope_version: str = "1.1"

    def to_dict(self) -> dict:
        return asdict(self)
