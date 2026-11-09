import pytest
from sqlalchemy.exc import IntegrityError

from omedetou_admin.models import (
    Card,
    ConnectionCandidate,
    ConnectionExercise,
    ConnectionExerciseVersion,
    ConnectionGenerationJob,
    ConnectionPublication,
    WorkflowStatus,
)


@pytest.fixture(autouse=True)
def source_card(db_session):
    # These tests exercise connection history/uniqueness, so its real card
    # parent must exist when runtime foreign-key enforcement is enabled.
    db_session.add(Card(id="card_0123456789ab", workflow_status=WorkflowStatus.PUBLISHED, original_payload={}, draft_payload={}))
    db_session.flush()


def candidate(key="usage_0123456789abcdef"):
    return ConnectionCandidate(
        source_usage_key=key,
        card_id="card_0123456789ab",
        usage_index=0,
        card_version=1,
        status="eligible",
        source_fingerprints={"grammar": "sha256_a"},
    )


def test_source_usage_key_is_unique(db_session):
    db_session.add_all([candidate(), candidate()])
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_versions_publications_and_jobs_keep_history(db_session):
    item = candidate()
    exercise = ConnectionExercise(
        id="exercise_0123456789ab",
        source_usage_key=item.source_usage_key,
        status="needs_review",
    )
    item.exercise = exercise
    exercise.versions.extend([
        ConnectionExerciseVersion(version_number=1, payload={"version": 1}, action="generated"),
        ConnectionExerciseVersion(version_number=2, payload={"version": 2}, action="edited"),
    ])
    exercise.publications.append(ConnectionPublication(version_number=2, payload={"published": 2}, source_fingerprints={"grammar": "sha256_a"}))
    item.generation_jobs.append(ConnectionGenerationJob(
        idempotency_key="idem-1", input_fingerprint="sha256_input", workflow_version="connection-exercise-v1", status="queued"
    ))
    db_session.add(item)
    db_session.commit()
    assert [version.version_number for version in exercise.versions] == [1, 2]
    assert exercise.publications[0].payload == {"published": 2}
    assert item.generation_jobs[0].idempotency_key == "idem-1"


def test_version_number_is_unique_per_exercise(db_session):
    item = candidate()
    exercise = ConnectionExercise(id="exercise_0123456789ab", source_usage_key=item.source_usage_key, status="needs_review")
    item.exercise = exercise
    exercise.versions.extend([
        ConnectionExerciseVersion(version_number=1, payload={}, action="generated"),
        ConnectionExerciseVersion(version_number=1, payload={}, action="edited"),
    ])
    db_session.add(item)
    with pytest.raises(IntegrityError):
        db_session.commit()
