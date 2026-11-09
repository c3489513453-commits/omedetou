from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import JobStatus, ProcessingJob


def client_for(runtime_root: Path) -> TestClient:
    return TestClient(create_app(Settings.from_env(project_root=runtime_root)))


def upload(client: TestClient, filename: str = "book.pdf", document_type: str = "scanned_pdf") -> dict:
    import io,json,zipfile
    from pypdf import PdfWriter
    stream=io.BytesIO()
    if document_type=='xmind':
        with zipfile.ZipFile(stream,'w') as archive:archive.writestr('content.json',json.dumps([{'rootTopic':{'title':'测试'}}]))
    else:
        writer=PdfWriter();writer.add_blank_page(width=100,height=100);writer.write(stream)
    response = client.post(
        "/api/sources",
        files={"file": (filename, stream.getvalue(), "application/pdf")},
        data={"document_type": document_type},
    )
    assert response.status_code == 200, response.text
    return response.json()


def job_payload(source_id: int, **changes) -> dict:
    payload = {
        "source_file_id": source_id,
        "document_title": "扫描教材",
        "document_type": "scanned_pdf",
        "pdf_start": 1,
        "pdf_end": 20,
        "declared_level": "N1",
    }
    payload.update(changes)
    return payload


def test_source_upload_sanitizes_filename_and_reuses_content(runtime_root: Path) -> None:
    with client_for(runtime_root) as client:
        first = upload(client, "../../evil.pdf")
        second = upload(client, "renamed.pdf")
    assert first["filename"] == "evil.pdf"
    assert first["reused"] is False
    assert second["reused"] is True
    assert first["id"] == second["id"]
    assert ".." not in first["stored_path"]


def test_dynamic_job_validation_by_source_type(runtime_root: Path) -> None:
    with client_for(runtime_root) as client:
        source = upload(client)
        missing_scan_fields = client.post("/api/processing-jobs", json=job_payload(source["id"], pdf_start=None, pdf_end=None, declared_level=None))
        ordinary = client.post("/api/processing-jobs", json=job_payload(source["id"], document_type="ordinary_pdf", pdf_start=None, pdf_end=None, declared_level=None))
        xmind_with_pages = client.post("/api/processing-jobs", json=job_payload(source["id"], document_type="xmind"))
        backwards = client.post("/api/processing-jobs", json=job_payload(source["id"], pdf_start=20, pdf_end=1))
    assert missing_scan_fields.status_code == 422
    assert ordinary.status_code == 200
    assert xmind_with_pages.status_code == 422
    assert backwards.status_code == 422


def test_uploaded_xmind_exposes_selectable_lessons(runtime_root: Path) -> None:
    import io
    import json
    import zipfile

    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as archive:
        archive.writestr("content.json", json.dumps([{"rootTopic": {"title": "综合2", "children": {"attached": [
            {"title": "第三课", "children": {"attached": [{"title": "语法A"}]}},
            {"title": "第四课", "children": {"attached": [{"title": "语法B"}, {"title": "说明"}]}},
        ]}}}], ensure_ascii=False))
    with client_for(runtime_root) as client:
        uploaded = client.post(
            "/api/sources",
            files={"file": ("综合2.xmind", body.getvalue(), "application/xmind")},
            data={"document_type": "xmind"},
        ).json()
        response = client.get(f"/api/sources/{uploaded['id']}/xmind-lessons")
    assert response.status_code == 200
    assert response.json()["items"] == [
        {"title": "第三课", "path": ["综合2", "第三课"], "topic_count": 1},
        {"title": "第四课", "path": ["综合2", "第四课"], "topic_count": 2},
    ]


def test_xmind_lessons_create_distinct_jobs_for_one_stored_file(runtime_root: Path) -> None:
    with client_for(runtime_root) as client:
        source = upload(client, "book.xmind", "xmind")
        base = {"source_file_id": source["id"], "document_type": "xmind"}
        third = client.post("/api/processing-jobs", json={**base, "document_title": "综合2 第三课", "xmind_lesson_path": ["综合2", "第三课"]})
        fourth = client.post("/api/processing-jobs", json={**base, "document_title": "综合2 第四课", "xmind_lesson_path": ["综合2", "第四课"]})
    assert third.status_code == fourth.status_code == 200
    assert third.json()["job"]["id"] != fourth.json()["job"]["id"]
    assert third.json()["job"]["pipeline_version"] == "1.2-highlights-v1"


def test_ranges_create_distinct_jobs_and_identical_success_is_reused(runtime_root: Path) -> None:
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        source = upload(client)
        first = client.post("/api/processing-jobs", json=job_payload(source["id"], pdf_start=1, pdf_end=20)).json()
        second = client.post("/api/processing-jobs", json=job_payload(source["id"], pdf_start=21, pdf_end=40)).json()
        overlap = client.post("/api/processing-jobs", json=job_payload(source["id"], pdf_start=15, pdf_end=25)).json()
        assert len({first["job"]["id"], second["job"]["id"], overlap["job"]["id"]}) == 3
        assert first["job"]["pipeline_version"] == "1.2-highlights-v1"

        with app.state.session_factory() as session:
            stored = session.get(ProcessingJob, first["job"]["id"])
            stored.status = JobStatus.COMPLETED
            session.commit()

        reused = client.post("/api/processing-jobs", json=job_payload(source["id"], pdf_start=1, pdf_end=20)).json()
        rerun = client.post("/api/processing-jobs?reprocess=true", json=job_payload(source["id"], pdf_start=1, pdf_end=20)).json()
    assert reused["reused"] is True
    assert reused["job"]["id"] == first["job"]["id"]
    assert rerun["reused"] is False
    assert rerun["job"]["id"] != first["job"]["id"]


def test_artifact_download_is_allowlisted_and_confined(runtime_root: Path) -> None:
    settings = Settings.from_env(project_root=runtime_root)
    app = create_app(settings)
    with TestClient(app) as client:
        source = upload(client)
        created = client.post("/api/processing-jobs", json=job_payload(source["id"])).json()["job"]
        job_root = settings.generated_root / "jobs" / str(created["id"])
        job_root.mkdir(parents=True)
        final = job_root / "final.json"
        final.write_text("{}", encoding="utf-8")
        outside = runtime_root / "outside.json"
        outside.write_text("secret", encoding="utf-8")
        with app.state.session_factory() as session:
            job = session.get(ProcessingJob, created["id"])
            job.artifact_paths = {"final": str(final), "candidate": str(outside)}
            session.commit()

        ok = client.get(f"/api/processing-jobs/{created['id']}/artifacts/final")
        unknown = client.get(f"/api/processing-jobs/{created['id']}/artifacts/not-allowed")
        escaped = client.get(f"/api/processing-jobs/{created['id']}/artifacts/candidate")
    assert ok.status_code == 200
    assert unknown.status_code == 404
    assert escaped.status_code == 400
