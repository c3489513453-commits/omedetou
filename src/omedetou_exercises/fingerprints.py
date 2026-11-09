from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass


def _normalize(value):
    if isinstance(value, str):
        return re.sub(r"\s+", " ", unicodedata.normalize("NFC", value)).strip()
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, dict):
        return {key: _normalize(value[key]) for key in sorted(value)}
    return value


def _hash(value) -> str:
    encoded = json.dumps(_normalize(value), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256_" + hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class SourceFingerprintSet:
    grammar_fingerprint: str
    connection_fingerprint: str
    example_fingerprint: str
    highlights_fingerprint: str

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


def fingerprint_source(card: dict, usage_index: int) -> SourceFingerprintSet:
    content = card["content"]
    usage = content["usages"][usage_index]
    example = usage["example"]
    return SourceFingerprintSet(
        grammar_fingerprint=_hash(content["grammar"]),
        connection_fingerprint=_hash(usage.get("connection")),
        example_fingerprint=_hash(example.get("ja")),
        highlights_fingerprint=_hash(example.get("highlights", [])),
    )


def source_usage_key(card_id: str, fingerprints: SourceFingerprintSet) -> str:
    digest = hashlib.sha256(f"{card_id}:{json.dumps(fingerprints.as_dict(), sort_keys=True)}".encode()).hexdigest()
    return f"usage_{digest[:16]}"


def semantic_context_fingerprint(card: dict, usage_index: int) -> str:
    """Generation context, separate from the four stable usage identity fields."""
    usage = card["content"]["usages"][usage_index]
    example = usage.get("example") or {}
    return _hash({"meaning": usage.get("meaning"), "reading": example.get("reading"), "zh": example.get("zh")})
