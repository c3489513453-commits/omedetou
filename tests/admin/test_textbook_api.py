import copy
import io
import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import select
from learning_auth import authenticate
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, JobStatus, ProcessingJob, SourceFile, Textbook, WorkflowStatus
from omedetou_admin.processing_pipeline import ProcessingPipeline
from omedetou_admin.processing_service import ProcessingService
from omedetou_admin.schemas import ProcessingJobCreate
from test_processing_pipeline import final_candidate


def pdf_bytes(width=100):
    writer = PdfWriter(); writer.add_blank_page(width=width, height=100)
    output = io.BytesIO(); writer.write(output)
    return output.getvalue()


def test_upload_owner_isolation_idempotency_selection_plan(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as a, TestClient(app) as b:
        authenticate(a, "a"); authenticate(b, "b")
        fields = {"name": "同名教材", "description": "个人资料", "color": "#687e87", "levels": '["N3","N2"]'}
        files = [("files", ("one.pdf", pdf_bytes(), "application/pdf")), ("files", ("two.pdf", pdf_bytes(200), "application/pdf"))]
        response = a.post("/api/learning/textbooks", data=fields, files=files, headers={"Idempotency-Key": "upload-a"})
        assert response.status_code == 200, response.text
        book_a = response.json()["item"]
        assert book_a["status"] == "waiting_configuration"
        assert len(book_a["jobs"]) == 2
        assert response.json()["selected_id"] is None
        assert a.post("/api/learning/textbooks/selection", json={"textbook_id": book_a["id"]}).status_code == 409
        retry = a.post("/api/learning/textbooks", data=fields, files=files, headers={"Idempotency-Key": "upload-a"})
        assert retry.json()["item"]["id"] == book_a["id"]
        book_b = b.post("/api/learning/textbooks", data=fields, files=files, headers={"Idempotency-Key": "upload-a"}).json()["item"]
        assert book_a["scope_title"] != book_b["scope_title"]
        assert b.get("/api/learning/textbooks").json()["items"][0]["id"] == book_b["id"]
        assert b.post("/api/learning/textbooks/selection", json={"textbook_id": book_a["id"]}).status_code == 404
        assert a.put(f'/api/learning/textbooks/{book_a["id"]}/plan', json={"daily_goal": 850}).json()["item"]["daily_goal"] == 850
        assert a.get("/api/learning/textbooks").json()["selected_id"] is None
        assert a.get("/api/learning/textbooks").json()["items"][0]["daily_goal"] == 850
        with app.state.session_factory() as db:
            jobs = list(db.scalars(select(ProcessingJob)))
            assert len(jobs) == 4 and jobs[0].task_key != jobs[2].task_key
        # A valid published private card may only be read by its owner.
        payload = json.loads((Path(__file__).parents[1] / "cards/fixtures/valid-highlights-v1.2.json").read_text(encoding="utf-8"))["cards"][0]
        payload["source"]["book_title"] = book_a["scope_title"]
        payload["content"]["usages"] = payload["content"]["usages"][:1]
        with app.state.session_factory.begin() as db:
            from omedetou_admin.models import CardVersion
            card = Card(id=payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=payload, draft_payload=payload, published_payload=payload, version_number=1)
            card.versions.append(CardVersion(version_number=1, payload=payload, action="publish"))
            db.add(card)
        assert a.get("/api/learning/cards").json()["cards"] == []
        assert b.get("/api/learning/cards").json()["cards"] == []
        from omedetou_admin.connection_repository import ConnectionCandidateRepository
        from omedetou_admin.connection_jobs import ConnectionJobService
        from test_connection_jobs import FakeDify
        from omedetou_admin.audio_assets import DEFAULT_AUDIO_PRESET, sync_published_audio_assets
        from omedetou_admin.models import AudioAssetStatus
        with app.state.session_factory() as db:
            card = db.get(Card, payload["id"])
            candidates = [ConnectionCandidateRepository(db).add_usage(card,index) for index in range(len(payload['content']['usages']))]
            service = ConnectionJobService(db, FakeDify()); service.enqueue([candidate.id for candidate in candidates])
            for candidate in candidates:service.run_next()
            assets = sync_published_audio_assets(db, card, DEFAULT_AUDIO_PRESET)
            for generated in assets:
                generated.status = AudioAssetStatus.PUBLISHED; generated.mp3_relative_path = "public/test/private.mp3"
            asset = assets[0]
            path = app.state.settings.audio_root / asset.mp3_relative_path
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b"mp3")
            db.commit(); asset_id = asset.id
        assert len(a.get("/api/learning/cards").json()["cards"]) == 1
        assert len(a.get("/api/learning/connection-exercises").json()["exercises"]) == len(payload["content"]["usages"])
        assert b.get("/api/learning/connection-exercises").json()["exercises"] == []
        assert a.get(f"/api/audio/public/{asset_id}").status_code == 200
        assert b.get(f"/api/audio/public/{asset_id}").status_code == 404
        assert b.post("/api/learning/comprehensive/start", json={"book_title": book_a["scope_title"]}).status_code == 404
        assert b.post("/api/learning/practice/sessions", json={"practice_type": "meaning", "level": "N3", "question_ids": [payload["id"] + "::0"]}).status_code == 422


@pytest.mark.parametrize("valid", [True, False])
def test_private_pipeline_publishes_valid_cards_without_review(db_session, runtime_root, valid):
    from omedetou_admin.models import LearningUser
    db_session.add(LearningUser(id="a", status="active")); db_session.flush()
    book = Textbook(id="a-book", title="同名", scope_title="private:a", owner_user_id="a", levels=[])
    db_session.add(book)
    source = SourceFile(filename="book.pdf", stored_path="book.pdf", sha256="e" * 64, media_type="application/pdf", size_bytes=3)
    db_session.add(source); db_session.commit()
    job, _ = ProcessingService(db_session).create_job(source.id, ProcessingJobCreate(source_file_id=source.id, document_title="资料", textbook_id=book.id, document_type="ordinary_pdf"))
    class Adapter:
        def prepare(self, job, source, root):
            root.mkdir(parents=True, exist_ok=True)
            path = root / "intermediate.json"
            path.write_text(json.dumps({"envelope_version":"1.1","document":{"title":"资料","type":"ordinary_pdf"},"extraction_method":"mineru_text","blocks":[],"warnings":[]}), encoding="utf-8")
            return path
    class Dify:
        def run(self, path, user):
            candidate = final_candidate()
            candidate["cards"][0]["source"]["level"] = "N3"
            if not valid:
                candidate["cards"][0]["content"]["usages"][0]["meaning"] = ""
            return json.dumps(candidate, ensure_ascii=False)
    ProcessingPipeline(lambda: db_session, runtime_root, Dify(), {"ordinary_pdf": Adapter()}).run(job.id)
    db_session.expire_all()
    saved = db_session.get(ProcessingJob, job.id)
    if not valid:
        assert saved.status == JobStatus.FAILED and saved.error_summary
        assert not any(card.published_payload for card in db_session.scalars(select(Card)))
        return
    assert saved.status == JobStatus.COMPLETED, saved.error_summary
    assert saved.result_summary["published"] == 1
    card = db_session.scalar(select(Card))
    assert card.workflow_status == WorkflowStatus.PUBLISHED
    assert card.published_payload["source"]["book_title"] == "private:a"
    assert db_session.get(Textbook, book.id).levels == ["N3"]


def test_unsupported_upload_is_explicit_and_does_not_register(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        result = client.post("/api/learning/textbooks", data={"name":"旧资料"}, files=[("files", ("book.doc", b"old word", "application/msword"))])
        assert result.status_code == 422 and ".docx" in result.json()["detail"]
        assert client.get("/api/learning/textbooks").json()["items"] == []
        broken = client.post("/api/learning/textbooks", data={"name":"损坏资料"}, files=[("files", ("book.pdf", b"not a pdf", "application/pdf"))])
        assert broken.status_code == 422


def test_private_connection_generation_publishes_after_validation(db_session):
    from test_connection_jobs import published_candidate, FakeDify
    from omedetou_admin.connection_jobs import ConnectionJobService
    from omedetou_admin.models import LearningUser
    from omedetou_admin.textbooks import textbook_item
    db_session.add(LearningUser(id="a", status="active")); db_session.flush()
    book = Textbook(id="private-book", title="自定义", scope_title="private:book", owner_user_id="a", levels=["N3"])
    db_session.add(book)
    candidate = published_candidate(db_session)
    card = db_session.get(Card, candidate.card_id)
    for attr in ("original_payload", "draft_payload", "published_payload"):
        payload = copy.deepcopy(getattr(card, attr)); payload["source"]["book_title"] = book.scope_title
        payload["content"]["usages"] = payload["content"]["usages"][:1]
        setattr(card, attr, payload)
    db_session.commit()
    before = textbook_item(db_session, book, "a", configured=True, connection_configured=False)
    assert before["status"] == "waiting_configuration" and before["missing_connections"] == 1
    service = ConnectionJobService(db_session, FakeDify())
    service.enqueue([candidate.id])
    result = service.run_next()
    assert result.status == "persisted"
    assert candidate.exercise.status == "published"
    after = textbook_item(db_session, book, "a", configured=True, connection_configured=True)
    assert after["connection_status"] == "ready" and after["missing_connections"] == 0
    assert after["audio_status"] == "unavailable" and after["status"] != "ready"


def test_public_progress_survives_historical_failed_job_and_selection_upload(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        payload = json.loads((Path(__file__).parents[1] / "cards/fixtures/valid-highlights-v1.2.json").read_text(encoding="utf-8"))["cards"][0]
        payload["source"]["book_title"] = "蓝宝书"
        with app.state.session_factory.begin() as db:
            db.add(Card(id=payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=payload, draft_payload=payload, published_payload=payload))
            source = SourceFile(filename="old.pdf", stored_path="old.pdf", sha256="a" * 64, media_type="application/pdf", size_bytes=3)
            db.add(source); db.flush()
            db.add(ProcessingJob(source_file_id=source.id, status=JobStatus.FAILED, document_type="ordinary_pdf", document_title="旧资料", book_title="蓝宝书", task_key="a" * 64))
        public = client.get("/api/learning/textbooks").json()["items"][0]
        assert public["status"] == "ready" and public["ingestion_status"] == "failed"
        assert client.post("/api/learning/textbooks/selection", json={"textbook_id":public["id"]}).status_code == 200
        uploaded = client.post("/api/learning/textbooks", data={"name":"新资料"}, files=[("files", ("book.pdf", pdf_bytes(), "application/pdf"))])
        assert uploaded.json()["selected_id"] == public["id"]
        assert client.get("/api/learning/textbooks").json()["selected_id"] == public["id"]
