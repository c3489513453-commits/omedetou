from __future__ import annotations

import copy
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from omedetou_exercises.schema import validate_exercise

from .models import ConnectionExercise, ConnectionExerciseVersion, ConnectionPublication


class ConnectionConflict(RuntimeError):
    pass


class ConnectionExerciseService:
    def __init__(self, session: Session):
        self.session = session

    def get(self, exercise_id: str) -> ConnectionExercise:
        item = self.session.get(ConnectionExercise, exercise_id)
        if item is None:
            raise KeyError(exercise_id)
        return item

    def _check(self, exercise: ConnectionExercise, expected_version: int) -> None:
        if exercise.current_version_number != expected_version:
            raise ConnectionConflict("exercise version changed")

    def _payload(self, exercise: ConnectionExercise) -> dict:
        if not exercise.versions:
            raise ConnectionConflict("exercise has no draft")
        return copy.deepcopy(exercise.versions[-1].payload)

    def _append(self, exercise: ConnectionExercise, payload: dict, action: str) -> int:
        number = (exercise.current_version_number or 0) + 1
        exercise.versions.append(ConnectionExerciseVersion(
            version_number=number, payload=copy.deepcopy(payload), action=action,
            morphology_summary={}, validation_summary={},
        ))
        exercise.current_version_number = number
        return number

    def save_draft(self, exercise_id: str, payload: dict, expected_version: int) -> ConnectionExercise:
        exercise = self.get(exercise_id); self._check(exercise, expected_version)
        if exercise.status in {"archived", "stale"}:
            raise ConnectionConflict(f"cannot edit {exercise.status} exercise")
        draft = copy.deepcopy(payload)
        draft["review"] = {"status": "needs_review", "issues": draft.get("review", {}).get("issues", [])}
        validate_exercise(draft)
        from .grammar_release import ensure_release
        from .models import Card
        card=self.session.get(Card,exercise.candidate.card_id)
        if card and card.published_payload:
            ensure_release(self.session,card).auto_release=False
        self._append(exercise, draft, "edited")
        exercise.status = "needs_review"
        self.session.commit()
        return exercise

    def approve(self, exercise_id: str, expected_version: int) -> ConnectionExercise:
        exercise = self.get(exercise_id); self._check(exercise, expected_version)
        if exercise.status not in {"needs_review", "approved"}:
            raise ConnectionConflict(f"cannot approve {exercise.status} exercise")
        payload = self._payload(exercise)
        payload["review"] = {"status": "approved", "issues": []}
        validate_exercise(payload)
        self._append(exercise, payload, "approved")
        exercise.status = "approved"
        self.session.commit()
        return exercise

    def publish(self, exercise_id: str, expected_version: int) -> ConnectionExercise:
        exercise = self.get(exercise_id); self._check(exercise, expected_version)
        if exercise.status != "approved":
            raise ConnectionConflict(f"cannot publish {exercise.status} exercise")
        payload = self._payload(exercise)
        payload["review"] = {"status": "published", "issues": []}
        validate_exercise(payload)
        number = self._append(exercise, payload, "published")
        publication = ConnectionPublication(
            version_number=number, payload=copy.deepcopy(payload),
            source_fingerprints=copy.deepcopy(payload["source"]),
        )
        exercise.publications.append(publication)
        exercise.status = "published"
        self.session.flush()
        exercise.current_publication_id = publication.id
        self.session.commit()
        return exercise

    def approve_and_publish(self, exercise_id: str, expected_version: int) -> ConnectionExercise:
        exercise = self.approve(exercise_id, expected_version)
        return self.publish(exercise_id, exercise.current_version_number)

    def return_to_approved(self, exercise_id: str, expected_version: int) -> ConnectionExercise:
        exercise = self.get(exercise_id); self._check(exercise, expected_version)
        if exercise.status != "published":
            raise ConnectionConflict(f"cannot return {exercise.status} exercise to approved")
        payload = self._payload(exercise)
        payload["review"] = {"status": "approved", "issues": []}
        self._append(exercise, payload, "returned_to_approved")
        exercise.status = "approved"
        exercise.current_publication_id = None
        now = datetime.now(timezone.utc)
        for publication in exercise.publications:
            if publication.withdrawn_at is None:
                publication.withdrawn_at = now
        self.session.commit()
        return exercise

    def delete(self, exercise_id: str) -> int:
        exercise = self.get(exercise_id)
        candidate = exercise.candidate
        candidate_id = candidate.id
        candidate.exercise = None
        candidate.status = "eligible"
        candidate.skip_reason = None
        self.session.commit()
        return candidate_id

    def archive(self, exercise_id: str, expected_version: int) -> ConnectionExercise:
        exercise = self.get(exercise_id); self._check(exercise, expected_version)
        payload = self._payload(exercise)
        self._append(exercise, payload, "archived")
        exercise.status = "archived"
        exercise.archived_at = datetime.now(timezone.utc)
        for publication in exercise.publications:
            if publication.withdrawn_at is None:
                publication.withdrawn_at = datetime.now(timezone.utc)
        self.session.commit()
        return exercise

    def restore(self, exercise_id: str, expected_version: int) -> ConnectionExercise:
        exercise = self.get(exercise_id); self._check(exercise, expected_version)
        if exercise.status != "archived":
            raise ConnectionConflict("only archived exercises can be restored")
        payload = self._payload(exercise)
        payload["review"] = {"status": "approved", "issues": []}
        self._append(exercise, payload, "restored")
        exercise.status = "approved"
        exercise.archived_at = None
        self.session.commit()
        return exercise
