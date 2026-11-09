import json
from pathlib import Path

from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


def import_card(client):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    response = client.post("/api/imports/json", files={"file":("card.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate":"false"})
    assert response.status_code == 200
    return document["cards"][0]["id"]


def test_review_shelf_prepares_candidates_without_releasing_to_learners(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        card_id = import_card(client)
        reviewed = client.post(f"/api/cards/{card_id}/review-complete", json={"connection_choice":"add"})
        assert reviewed.status_code == 200
        response = client.get("/api/connection-candidates", params={"card_id":card_id, "status":"eligible"})
        assert response.status_code == 200
        assert len(response.json()["items"]) == 1
        from omedetou_admin.models import Card
        from omedetou_admin.grammar_release import released_payload
        with client.app.state.session_factory() as db:
            assert released_payload(db,db.get(Card,card_id)) is None


def test_publish_creates_connection_candidates_from_published_card(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        card_id = import_card(client)
        published = client.post(f"/api/cards/{card_id}/publish")
        response = client.get("/api/connection-candidates", params={"card_id":card_id, "status":"eligible"})

        assert published.status_code == 200
        assert len(response.json()["items"]) == 1
        assert response.json()["items"][0]["usage_index"] == 0


def test_archived_knowledge_card_is_hidden_from_candidates_and_cannot_generate(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        candidate_id = client.get("/api/connection-candidates").json()["items"][0]["id"]

        client.post(f"/api/cards/{card_id}/archive")

        assert client.get("/api/connection-candidates").json()["items"] == []
        blocked = client.post("/api/connection-generation-jobs", json={"candidate_ids":[candidate_id]})
        assert blocked.status_code == 409


def test_generate_without_connection_dify_key_is_rejected_without_creating_job(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        item = client.get("/api/connection-candidates").json()["items"][0]
        response = client.post("/api/connection-generation-jobs", json={"candidate_ids":[item["id"]]})

        assert response.status_code == 409
        assert "Dify" in response.json()["detail"]
        jobs = client.get("/api/connection-generation-jobs").json()
        assert jobs["items"] == []


def test_failed_generation_job_can_be_retried(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.app.state.secret_store.put_connection_dify_key("app-test-connection")
        client.app.state.connection_job_runner.enqueue = lambda _job_id: None
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        candidate = client.get("/api/connection-candidates").json()["items"][0]
        created = client.post("/api/connection-generation-jobs", json={"candidate_ids":[candidate["id"]]}).json()

        with client.app.state.session_factory() as session:
            from omedetou_admin.models import ConnectionGenerationJob
            job = session.get(ConnectionGenerationJob, created["job_ids"][0])
            job.status = "generation_failed"
            job.candidate.status = "generation_failed"
            job.error_summary = "invalid_param"
            session.commit()

        retried = client.post(f"/api/connection-generation-jobs/{created['job_ids'][0]}/retry")
        assert retried.status_code == 200
        assert retried.json()["status"] == "queued"
        jobs = client.get("/api/connection-generation-jobs").json()["items"]
        assert jobs[0]["error_summary"] is None


def test_failed_generation_job_can_be_deleted_and_candidate_restored(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.app.state.secret_store.put_connection_dify_key("app-test-connection")
        client.app.state.connection_job_runner.enqueue = lambda _job_id: None
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        candidate = client.get("/api/connection-candidates").json()["items"][0]
        created = client.post(
            "/api/connection-generation-jobs", json={"candidate_ids": [candidate["id"]]}
        ).json()
        job_id = created["job_ids"][0]

        with client.app.state.session_factory() as session:
            from omedetou_admin.models import ConnectionGenerationJob

            job = session.get(ConnectionGenerationJob, job_id)
            job.status = "generation_failed"
            job.candidate.status = "generation_failed"
            session.commit()

        deleted = client.delete(f"/api/connection-generation-jobs/{job_id}")

        assert deleted.status_code == 200
        assert deleted.json() == {"deleted": True, "candidate_id": candidate["id"]}
        assert client.get("/api/connection-generation-jobs").json()["items"] == []
        restored = client.get("/api/connection-candidates").json()["items"][0]
        assert restored["status"] == "eligible"


def test_non_failed_generation_job_cannot_be_deleted(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.app.state.secret_store.put_connection_dify_key("app-test-connection")
        client.app.state.connection_job_runner.enqueue = lambda _job_id: None
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        candidate = client.get("/api/connection-candidates").json()["items"][0]
        created = client.post(
            "/api/connection-generation-jobs", json={"candidate_ids": [candidate["id"]]}
        ).json()

        blocked = client.delete(
            f"/api/connection-generation-jobs/{created['job_ids'][0]}"
        )

        assert blocked.status_code == 409


def test_failed_job_cannot_retry_after_source_card_is_archived(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.app.state.secret_store.put_connection_dify_key("app-test-connection")
        client.app.state.connection_job_runner.enqueue = lambda _job_id: None
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        candidate = client.get("/api/connection-candidates").json()["items"][0]
        created = client.post("/api/connection-generation-jobs", json={"candidate_ids":[candidate["id"]]}).json()

        with client.app.state.session_factory() as session:
            from omedetou_admin.models import ConnectionGenerationJob
            job = session.get(ConnectionGenerationJob, created["job_ids"][0])
            job.status = "generation_failed"
            job.candidate.status = "generation_failed"
            session.commit()

        client.post(f"/api/cards/{card_id}/archive")
        blocked = client.post(f"/api/connection-generation-jobs/{created['job_ids'][0]}/retry")

        assert blocked.status_code == 409


def test_connection_exercise_detail_returns_current_review_payload(runtime_root):
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        card_id = import_card(client)
        client.post(f"/api/cards/{card_id}/publish")
        candidate = client.get("/api/connection-candidates").json()["items"][0]

        with client.app.state.session_factory() as session:
            from omedetou_admin.models import ConnectionCandidate, ConnectionExercise, ConnectionExerciseVersion
            payload = json.loads((Path(__file__).parents[1] / "exercises" / "fixtures" / "valid-connection-exercise-v1.json").read_text(encoding="utf-8"))
            payload["source"]["card_id"] = card_id
            payload["source"]["source_usage_key"] = candidate["source_usage_key"]
            exercise = ConnectionExercise(id=payload["exercise_id"], source_usage_key=candidate["source_usage_key"], status="needs_review", current_version_number=1)
            exercise.versions.append(ConnectionExerciseVersion(version_number=1, payload=payload, action="generated"))
            session.get(ConnectionCandidate, candidate["id"]).exercise = exercise
            session.commit()

        response = client.get(f"/api/connection-exercises/{payload['exercise_id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "needs_review"
        assert response.json()["version_number"] == 1
        assert response.json()["payload"]["exercise_id"] == payload["exercise_id"]
        assert response.json()["payload"]["question"]["reading"] == "どりょくしたかいがあって、ごうかくできた。"
        assert response.json()["payload"]["question"]["translation_zh"] == "努力有了回报，成功考上了。"
        assert response.json()["payload"]["grammar_meaning_zh"] == "表示努力得到了回报。"
        assert response.json()["payload"]["question"]["grammar_highlights"][0]["surface"] == "甲斐があって"
        assert response.json()["payload"]["source"]["document_type"] == "ordinary_pdf"
        assert response.json()["payload"]["source"]["display"] == "第三册12课重点语法"
        assert "level" in response.json()["payload"]["source"]
        edited = response.json()["payload"]
        edited["explanation"] = "后台校对后的说明"
        saved = client.put(f"/api/connection-exercises/{payload['exercise_id']}/draft",
                           json={"payload": edited, "expected_version": 1})
        assert saved.status_code == 200, saved.text
        with client.app.state.session_factory() as session:
            stored = session.get(ConnectionExercise, payload["exercise_id"]).versions[-1].payload
            assert stored["explanation"] == "后台校对后的说明"
            assert "display" not in stored["source"]
        edited["options"] = []
        invalid = client.put(f"/api/connection-exercises/{payload['exercise_id']}/draft",
                             json={"payload": edited, "expected_version": saved.json()["version_number"]})
        assert invalid.status_code == 422


def test_connection_exercise_approve_and_publish_route_is_registered(runtime_root):
    from omedetou_admin.api.connection_exercises import router

    routes = {(route.path, method) for route in router.routes for method in getattr(route, "methods", set())}

    assert ("/api/connection-exercises/{exercise_id}/approve-and-publish", "POST") in routes
    assert ("/api/connection-exercises/{exercise_id}/return-to-approved", "POST") in routes
    assert ("/api/connection-exercises/{exercise_id}", "DELETE") in routes
