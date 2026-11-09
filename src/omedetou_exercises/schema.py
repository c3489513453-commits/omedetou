from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


@lru_cache(maxsize=1)
def load_exercise_schema() -> dict:
    path = Path(__file__).resolve().parents[2] / "schemas" / "connection-exercise-v1.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def validate_exercise(document: dict) -> None:
    Draft202012Validator(
        load_exercise_schema(),
        format_checker=Draft202012Validator.FORMAT_CHECKER,
    ).validate(document)
    question = document["question"]
    if question["answer_end"] <= question["answer_start"]:
        raise ValidationError("answer_end must be greater than answer_start")
    options = document["options"]
    option_ids = [item["id"] for item in options]
    if len(option_ids) != len(set(option_ids)):
        raise ValidationError("option ids must be unique")
    if document["correct_option_id"] not in option_ids:
        raise ValidationError("correct_option_id must reference an option")
