import copy
import json
from pathlib import Path

import pytest

from omedetou_admin.connection_repository import ConnectionCandidateRepository
from omedetou_admin.connection_service import ConnectionConflict, ConnectionExerciseService
from omedetou_admin.api.connection_exercises import _exercise_payload
from omedetou_admin.models import Card, CardVersion, ConnectionExercise, ConnectionExerciseVersion, WorkflowStatus


CARD = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"
EXERCISE = Path(__file__).parents[1] / "exercises" / "fixtures" / "valid-connection-exercise-v1.json"


def setup_exercise(session):
    card_payload = json.loads(CARD.read_text(encoding="utf-8"))["cards"][0]
    card = Card(id=card_payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=card_payload, draft_payload=card_payload, published_payload=card_payload, version_number=2)
    card.versions.append(CardVersion(version_number=2, payload=card_payload, action="publish"))
    session.add(card); session.flush()
    candidate = ConnectionCandidateRepository(session).add_usage(card, 0)
    payload = json.loads(EXERCISE.read_text(encoding="utf-8"))
    payload["source"]["card_id"] = card.id
    payload["source"]["source_usage_key"] = candidate.source_usage_key
    exercise = ConnectionExercise(id=payload["exercise_id"], source_usage_key=candidate.source_usage_key, status="needs_review", current_version_number=1)
    exercise.versions.append(ConnectionExerciseVersion(version_number=1, payload=payload, action="generated"))
    candidate.exercise = exercise
    session.commit()
    return exercise


def test_edit_approve_and_publish_create_immutable_history(db_session):
    exercise = setup_exercise(db_session); service = ConnectionExerciseService(db_session)
    edited = copy.deepcopy(exercise.versions[0].payload); edited["explanation"] = "人工修订解释。"
    service.save_draft(exercise.id, edited, expected_version=1)
    assert [v.action for v in exercise.versions] == ["generated", "edited"]
    service.approve(exercise.id, expected_version=2)
    assert exercise.status == "approved"
    service.publish(exercise.id, expected_version=3)
    assert exercise.status == "published"
    assert len(exercise.publications) == 1
    assert exercise.publications[0].payload["explanation"] == "人工修订解释。"
    assert exercise.versions[0].payload["explanation"] != "人工修订解释。"


def test_stale_and_optimistic_conflicts_block_publication(db_session):
    exercise = setup_exercise(db_session); service = ConnectionExerciseService(db_session)
    with pytest.raises(ConnectionConflict): service.approve(exercise.id, expected_version=99)
    exercise.status = "stale"; db_session.commit()
    with pytest.raises(ConnectionConflict): service.publish(exercise.id, expected_version=1)


def test_archive_and_restore_preserve_publication_history(db_session):
    exercise = setup_exercise(db_session); service = ConnectionExerciseService(db_session)
    service.approve(exercise.id, 1); service.publish(exercise.id, 2)
    service.archive(exercise.id, 3)
    assert exercise.status == "archived" and exercise.publications[0].withdrawn_at is not None
    service.restore(exercise.id, 4)
    assert exercise.status == "approved"
    assert len(exercise.publications) == 1


def test_approve_and_publish_records_two_actions(db_session):
    exercise = setup_exercise(db_session); service = ConnectionExerciseService(db_session)
    service.approve_and_publish(exercise.id, 1)
    assert [v.action for v in exercise.versions][-2:] == ["approved", "published"]


def test_published_exercise_can_return_to_approved(db_session):
    exercise = setup_exercise(db_session); service = ConnectionExerciseService(db_session)
    service.approve_and_publish(exercise.id, 1)

    service.return_to_approved(exercise.id, 3)

    assert exercise.status == "approved"
    assert exercise.current_publication_id is None
    assert exercise.publications[0].withdrawn_at is not None
    assert exercise.versions[-1].action == "returned_to_approved"


def test_deleting_exercise_restores_its_candidate(db_session):
    exercise = setup_exercise(db_session); service = ConnectionExerciseService(db_session)
    candidate = exercise.candidate

    candidate_id = service.delete(exercise.id)

    assert candidate_id == candidate.id
    assert candidate.status == "eligible"
    assert candidate.exercise is None


def test_legacy_exercise_payload_reuses_reviewed_card_learning_fields(db_session):
    exercise = setup_exercise(db_session)

    payload = _exercise_payload(db_session, exercise)

    assert payload["question"]["reading"] == "どりょくしたかいがあって、ごうかくできた。"
    assert payload["question"]["translation_zh"] == "努力有了回报，成功考上了。"
    assert payload["grammar_meaning_zh"] == "表示努力得到了回报。"
    assert payload["question"]["grammar_highlights"] == [
        {"kind":"grammar", "group":0, "start":4, "end":10, "surface":"甲斐があって"}
    ]
    assert payload["source"]["document_type"] == "ordinary_pdf"
    assert payload["source"]["display"] == "第三册12课重点语法"
    assert "level" in payload["source"]
