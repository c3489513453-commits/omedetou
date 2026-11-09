import copy
import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from omedetou_exercises.schema import validate_exercise
from omedetou_exercises.types import CandidateStatus, ExerciseStatus


FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_valid_connection_exercise_v1():
    validate_exercise(load("valid-connection-exercise-v1.json"))


def test_invalid_fixture_is_rejected():
    with pytest.raises(ValidationError):
        validate_exercise(load("invalid-connection-exercise-v1.json"))


@pytest.mark.parametrize(
    "mutate",
    [
        lambda item: item["options"].__setitem__(1, {"id": "option_1", "text": "待つ"}),
        lambda item: item.__setitem__("correct_option_id", "option_missing"),
        lambda item: item["question"].__setitem__("answer_end", 3),
        lambda item: item["source"].pop("highlights_fingerprint"),
        lambda item: item.__setitem__("raw_candidate", {}),
    ],
)
def test_rejects_invalid_relationships_and_backend_fields(mutate):
    document = copy.deepcopy(load("valid-connection-exercise-v1.json"))
    mutate(document)
    with pytest.raises(ValidationError):
        validate_exercise(document)


def test_domain_status_values_are_stable():
    assert CandidateStatus.ELIGIBLE.value == "eligible"
    assert CandidateStatus.SKIPPED.value == "skipped"
    assert ExerciseStatus.NEEDS_REVIEW.value == "needs_review"
    assert ExerciseStatus.APPROVED.value == "approved"
    assert ExerciseStatus.PUBLISHED.value == "published"
    assert ExerciseStatus.STALE.value == "stale"
