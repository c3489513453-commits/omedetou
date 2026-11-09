import hashlib
import json
import re
import unicodedata


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", value)).strip()


def _normalize_value(value):
    if isinstance(value, str):
        return _normalize(value)
    if isinstance(value, dict):
        return {key: _normalize_value(value[key]) for key in sorted(value)}
    return value


def build_card_id(source: dict, grammar: str, variants: list[str]) -> str:
    payload = {
        "source": _normalize_value(source),
        "grammar": _normalize(grammar),
        "variants": sorted({_normalize(item) for item in variants}),
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return f"card_{hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:12]}"
