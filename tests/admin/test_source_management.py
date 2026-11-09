import json
from pathlib import Path

from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, ImportBatch, JobStatus, ProcessingJob, SourceFile


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-multi-usage-v1.1.json"


def test_json_import_creates_batch_and_source_management_lists_it(runtime_root):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        response = client.post(
            "/api/imports/json",
            files={"file": ("lesson.json", json.dumps(document).encode(), "application/json")},
            data={"allow_candidate": "false"},
        )
        sources = client.get("/api/source-management")

    assert response.status_code == 200
    assert response.json()["batch_id"] > 0
    assert sources.status_code == 200
    assert sources.json()["unattached_batches"][0]["filename"] == "lesson.json"
    assert sources.json()["unattached_batches"][0]["card_count"] == 1


def test_source_fields_save_and_resolve_matching_missing_issues(runtime_root):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    card = document["cards"][0]
    card["source"]["document_type"] = "scanned_pdf"
    card["source"]["level"] = None
    card["review"] = {"status": "needs_review", "issues": [], "extraction_method": "mineru_ocr"}
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.post("/api/imports/json", files={"file": ("scan.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate": "true"})
        detail = client.get(f"/api/cards/{card['id']}").json()
        detail["draft_payload"]["source"]["level"] = "N2"
        saved = client.put(f"/api/cards/{card['id']}/draft", json={"payload": detail["draft_payload"], "expected_version": detail["version_number"]})

    assert saved.status_code == 200
    assert saved.json()["draft_payload"]["source"]["level"] == "N2"
    assert all(issue["type"] != "level_missing" for issue in saved.json()["issues"])


def test_delete_one_card_writes_backup_and_removes_database_record(runtime_root):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    card_id = document["cards"][0]["id"]
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.post("/api/imports/json", files={"file": ("one.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate": "false"})
        deleted = client.delete(f"/api/cards/{card_id}")
        missing = client.get(f"/api/cards/{card_id}")

    assert deleted.status_code == 200
    assert missing.status_code == 404
    assert Path(deleted.json()["backup_path"]).exists()


def test_delete_batch_only_removes_its_cards_and_marks_batch_deleted(runtime_root):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    second = json.loads(json.dumps(document))
    second["cards"][0]["id"] = "card_b82f06c01931"
    second["cards"][0]["content"]["grammar"] = "～第二批"
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        first = client.post("/api/imports/json", files={"file": ("first.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate": "false"}).json()
        client.post("/api/imports/json", files={"file": ("second.json", json.dumps(second).encode(), "application/json")}, data={"allow_candidate": "false"})
        first_listing = client.get("/api/cards", params={"import_batch_id": first["batch_id"]})
        deleted = client.delete(f"/api/import-batches/{first['batch_id']}")
        listing = client.get("/api/cards")

    assert first_listing.json()["total"] == 1
    assert first_listing.json()["items"][0]["id"] == document["cards"][0]["id"]
    assert deleted.status_code == 200
    assert deleted.json()["deleted_cards"] == 1
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == "card_b82f06c01931"
    assert Path(deleted.json()["backup_path"]).exists()


def test_processing_import_can_link_cards_to_source_and_batch(db_session):
    source = SourceFile(filename="book.pdf", stored_path="book.pdf", sha256="c" * 64, media_type="application/pdf", size_bytes=3)
    batch = ImportBatch(filename="book.pdf", kind="processing", source_file=source)
    db_session.add(batch); db_session.commit()
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    from omedetou_admin.card_service import CardService
    CardService(db_session).import_document(document, filename="book.pdf", allow_candidate=False, source_file_id=source.id, import_batch_id=batch.id)
    saved = db_session.get(Card, document["cards"][0]["id"])
    assert saved.source_file_id == source.id
    assert saved.import_batch_id == batch.id


def test_source_board_groups_file_versions_and_lists_every_processing_record(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with app.state.session_factory() as session:
        first = SourceFile(filename="综合2知识点.xmind", stored_path="a/source.xmind", sha256="a" * 64, media_type="application/xmind", size_bytes=100)
        second = SourceFile(filename="综合2知识点.xmind", stored_path="b/source.xmind", sha256="b" * 64, media_type="application/xmind", size_bytes=120)
        session.add_all([first, second]); session.flush()
        jobs = [
            ProcessingJob(source_file_id=first.id, status=JobStatus.COMPLETED, document_type="xmind", document_title="综合2知识点 第一课", xmind_lesson_path=["综合2", "第一课"], pipeline_version="1.1-reading-v1", task_key="a", artifact_paths={}, result_summary={}),
            ProcessingJob(source_file_id=second.id, status=JobStatus.FAILED, document_type="xmind", document_title="综合2知识点 第四课", xmind_lesson_path=["综合2", "第四课"], pipeline_version="1.1-reading-v1", task_key="b", artifact_paths={}, result_summary={}),
        ]
        session.add_all(jobs); session.flush()
        session.add(ImportBatch(filename="综合2知识点.xmind", kind="processing", source_file_id=first.id, processing_job_id=jobs[0].id))
        session.commit()
    with TestClient(app) as client:
        data = client.get("/api/source-management").json()

    assert len(data["documents"]) == 1
    board = data["documents"][0]
    assert board["title"] == "综合2知识点.xmind"
    assert len(board["file_versions"]) == 2
    assert [item["lesson"] for item in board["records"]] == ["第一课"]
    assert [item["status"] for item in board["records"]] == ["completed"]


def test_deleting_last_batch_removes_its_source_board(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with app.state.session_factory() as session:
        source = SourceFile(filename="only.pdf", stored_path="only/source.pdf", sha256="c" * 64, media_type="application/pdf", size_bytes=100)
        session.add(source); session.flush()
        job = ProcessingJob(source_file_id=source.id, status=JobStatus.COMPLETED, document_type="ordinary_pdf", document_title="only", pipeline_version="1.1-reading-v1", task_key="only", artifact_paths={}, result_summary={})
        session.add(job); session.flush()
        batch = ImportBatch(filename="only.pdf", kind="processing", source_file_id=source.id, processing_job_id=job.id)
        session.add(batch); session.commit(); batch_id = batch.id
    with TestClient(app) as client:
        before = client.get("/api/source-management").json()
        deleted = client.delete(f"/api/import-batches/{batch_id}")
        after = client.get("/api/source-management").json()
    assert len(before["documents"]) == 1
    assert deleted.status_code == 200
    assert after["documents"] == []
