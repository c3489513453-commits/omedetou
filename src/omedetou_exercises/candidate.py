from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


@lru_cache(maxsize=1)
def _schema() -> dict:
    path = Path(__file__).resolve().parents[2] / "schemas" / "connection-exercise-candidate-v1.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def parse_candidate(raw: str) -> dict:
    text = raw.strip()
    reasoning = re.match(r"<think>.*?</think>\s*", text, re.DOTALL | re.IGNORECASE)
    if reasoning:
        text = text[reasoning.end():]
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1)
    try:
        candidate = json.loads(text)
        Draft202012Validator(_schema()).validate(candidate)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"Invalid connection exercise candidate: {exc}") from exc
    if candidate["needs_review"] and not candidate["issues"]:
        raise ValueError("needs_review candidate must include issues")
    if candidate["suitability"] == "suitable":
        required_text = ("question_reading", "question_translation_zh", "grammar_meaning_zh")
        if candidate["target_highlight_group"] is None or not candidate["answer_surface"] or not candidate["explanation"].strip() or any(not candidate.get(key) for key in required_text):
            raise ValueError("suitable candidate is incomplete")
    return candidate
