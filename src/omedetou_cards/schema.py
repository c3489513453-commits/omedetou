import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


@lru_cache(maxsize=3)
def load_schema(version: str = "1.0") -> dict:
    filenames = {
        "1.0": "grammar-card-v1.schema.json",
        "1.1": "grammar-card-v1.1.schema.json",
        "1.2": "grammar-card-v1.2.schema.json",
    }
    if version not in filenames:
        raise ValidationError(f"Unsupported grammar card schema version: {version}")
    schema_path = Path(__file__).resolve().parents[2] / "schemas" / filenames[version]
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_document(data: dict, expected_version: str | None = None) -> None:
    version = data.get("schema_version")
    if expected_version is not None and version != expected_version:
        raise ValidationError(f"Expected schema version {expected_version}, found {version}")
    Draft202012Validator(
        load_schema(version),
        format_checker=Draft202012Validator.FORMAT_CHECKER,
    ).validate(data)
