from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class WorkflowError:
    path: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class WorkflowChunk:
    chunk_id: str
    index: int
    source: dict
    text: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)
