import copy
import json
from pathlib import Path
import pytest

from fastapi.testclient import TestClient
from learning_auth import authenticate

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.connection_service import ConnectionExerciseService
from omedetou_admin.connection_repository import ConnectionCandidateRepository
from omedetou_admin.models import Card, CardVersion, ConnectionExercise, ConnectionExerciseVersion, WorkflowStatus
from omedetou_exercises.fingerprints import fingerprint_source


CARD = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"
EXERCISE = Path(__file__).parents[1] / "exercises" / "fixtures" / "valid-connection-exercise-v1.json"


def setup_exercise(session):
    card_payload = json.loads(CARD.read_text(encoding="utf-8"))["cards"][0]
    card = Card(id=card_payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=card_payload, draft_payload=card_payload, published_payload=card_payload, version_number=2)
    card.versions.append(CardVersion(version_number=2, payload=card_payload, action="publish"))
    session.add(card)
    session.flush()
    candidate = ConnectionCandidateRepository(session).add_usage(card, 0)
    payload = json.loads(EXERCISE.read_text(encoding="utf-8"))
    payload["source"]["card_id"] = card.id
    payload["source"]["source_usage_key"] = candidate.source_usage_key
    payload["source"].update(fingerprint_source(card.published_payload, 0).as_dict())
    exercise = ConnectionExercise(id=payload["exercise_id"], source_usage_key=candidate.source_usage_key, status="needs_review", current_version_number=1)
    exercise.versions.append(ConnectionExerciseVersion(version_number=1, payload=payload, action="generated"))
    candidate.exercise = exercise
    session.commit()
    return exercise


def _publish(app):
    with app.state.session_factory() as session:
        exercise = setup_exercise(session)
        ConnectionExerciseService(session).approve_and_publish(exercise.id, 1)
        exercise_id = exercise.id
    return exercise_id


def test_learning_api_returns_only_current_valid_publication(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        exercise_id = _publish(app)
        response = client.get("/api/learning/connection-exercises")
        assert response.status_code == 200
        assert response.json()["schema_version"] == "1.0"
        assert [item["exercise_id"] for item in response.json()["exercises"]] == [exercise_id]


def test_empty_draft_and_approved_without_publication_return_empty(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []
        with app.state.session_factory() as session:
            exercise = setup_exercise(session)
            ConnectionExerciseService(session).approve(exercise.id, 1)
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []


def test_existing_publication_survives_unchanged_regeneration_until_republished(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        exercise_id = _publish(app)
        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            exercise.status = "needs_review"
            session.commit()
        assert [item["exercise_id"] for item in client.get("/api/learning/connection-exercises").json()["exercises"]] == [exercise_id]


@pytest.mark.parametrize("field", ["meaning", "zh", "reading"])
def test_semantic_republication_cannot_reexpose_old_publication_after_regeneration(runtime_root, field):
    from omedetou_admin.connection_jobs import ConnectionJobService
    from tests.admin.test_connection_jobs import FakeDify
    from tests.admin.test_connection_candidates import republish
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        exercise_id = _publish(app)
        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            old_publication_id = exercise.current_publication_id
            card = session.get(Card, exercise.candidate.card_id)
            def change(payload):
                usage = payload["content"]["usages"][0]
                target = usage if field == "meaning" else usage["example"]
                target[field] += "（修订）"
            republish(session, card, change)
            assert exercise.current_publication_id is None
            assert exercise.publications[-1].withdrawn_at is not None
            candidate_id = exercise.candidate.id
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []
        with app.state.session_factory() as session:
            jobs = ConnectionJobService(session, FakeDify())
            jobs.enqueue([candidate_id])
            assert jobs.run_next().status == "persisted"
            exercise = session.get(ConnectionExercise, exercise_id)
            assert exercise.status == "needs_review"
            assert exercise.current_publication_id is None
            assert any(p.id == old_publication_id for p in exercise.publications)
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []
        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            ConnectionExerciseService(session).approve_and_publish(exercise.id, exercise.current_version_number)
            assert exercise.current_publication_id != old_publication_id
        visible = client.get("/api/learning/connection-exercises").json()["exercises"]
        assert len(visible) == 1
        current_value = visible[0]["grammar_meaning_zh"] if field == "meaning" else visible[0]["question"]["translation_zh" if field == "zh" else "reading"]
        assert current_value.endswith("（修订）")


def test_archived_exercise_and_archived_source_card_are_suppressed(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        exercise_id = _publish(app)
        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            exercise.status = "archived"
            session.commit()
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []
        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            exercise.status = "published"
            card = session.get(Card, exercise.candidate.card_id)
            card.versions.append(CardVersion(version_number=3, payload=card.draft_payload, action="archive"))
            session.commit()
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []


def test_learning_api_suppresses_stale_archived_invalid_and_source_drift(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        exercise_id = _publish(app)
        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            card = session.get(Card, exercise.candidate.card_id)
            changed = copy.deepcopy(card.draft_payload)
            changed["content"]["grammar"] = "来源已变化"
            card.draft_payload = changed
            session.commit()
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []

        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            card = session.get(Card, exercise.candidate.card_id)
            card.draft_payload = copy.deepcopy(card.original_payload)
            exercise.status = "stale"
            session.commit()
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []

        with app.state.session_factory() as session:
            exercise = session.get(ConnectionExercise, exercise_id)
            exercise.status = "published"
            exercise.publications[-1].payload = {"schema_version": "broken"}
            session.commit()
        assert client.get("/api/learning/connection-exercises").json()["exercises"] == []
