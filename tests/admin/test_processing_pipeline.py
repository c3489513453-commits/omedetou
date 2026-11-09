import json
from pathlib import Path

from omedetou_admin.models import JobStatus, ProcessingJob, SourceFile
from omedetou_admin.processing_pipeline import ProcessingPipeline
from omedetou_admin.schemas import ProcessingJobCreate
from omedetou_admin.processing_service import ProcessingService


def final_candidate():
    return {"chunk_id": "chunk_0001", "cards": [{
        "content": {"grammar": "～例", "variants": [], "usages": [{"meaning": "含义", "connection": None, "collocations": [], "example": {"ja": None, "zh": None, "grammar_matches": []}, "notes": None}]},
        "source": {"display": "测试资料", "document_title": "测试资料", "document_type": "ordinary_pdf", "level": None, "volume": None, "lesson": None, "page": None},
        "review": {"status": "ready", "issues": [], "extraction_method": "mineru_text"},
    }]}


def test_pipeline_persists_stages_and_imports_cards(db_session, runtime_root):
    source_path = runtime_root / "book.pdf"; source_path.write_bytes(b"pdf")
    source = SourceFile(filename="book.pdf", stored_path="book.pdf", sha256="a" * 64, media_type="application/pdf", size_bytes=3)
    db_session.add(source); db_session.commit()
    job, _ = ProcessingService(db_session).create_job(source.id, ProcessingJobCreate(source_file_id=source.id, document_title="测试资料", book_title="蓝宝书", document_type="ordinary_pdf"))
    calls = []

    class Adapter:
        def prepare(self, job, source, root):
            calls.append("parse"); root.mkdir(parents=True, exist_ok=True)
            path = root / "intermediate.json"
            path.write_text(json.dumps({"envelope_version":"1.1","document":{"title":"测试资料","type":"ordinary_pdf"},"extraction_method":"mineru_text","blocks":[],"warnings":[]}), encoding="utf-8")
            return path
    class Dify:
        def run(self, path, user): calls.append("dify"); return json.dumps(final_candidate(), ensure_ascii=False)

    pipeline = ProcessingPipeline(lambda: db_session, runtime_root, Dify(), {"ordinary_pdf": Adapter()})
    pipeline.run(job.id)
    db_session.expire_all(); saved = db_session.get(ProcessingJob, job.id)
    assert calls == ["parse", "dify"]
    assert saved.status == JobStatus.COMPLETED
    assert saved.last_safe_stage == "imported"
    assert saved.result_summary["imported"] == 1
    assert {"intermediate", "candidate", "final"} <= set(saved.artifact_paths)
    final = json.loads(Path(saved.artifact_paths["final"]).read_text(encoding="utf-8"))
    assert final["schema_version"] == "1.2"
    assert final["cards"][0]["source"]["book_title"] == "蓝宝书"
    assert final["cards"][0]["content"]["reading"] == "～れい"
    assert final["cards"][0]["content"]["usages"][0]["example"]["reading"] is None
    assert final["cards"][0]["content"]["usages"][0]["example"]["highlights"] == []


def test_retry_skips_existing_parser_and_dify_artifacts(db_session, runtime_root):
    source = SourceFile(filename="book.pdf", stored_path="book.pdf", sha256="b" * 64, media_type="application/pdf", size_bytes=3)
    db_session.add(source); db_session.commit()
    job, _ = ProcessingService(db_session).create_job(source.id, ProcessingJobCreate(source_file_id=source.id, document_title="测试资料", document_type="ordinary_pdf"))
    root = runtime_root / "jobs" / str(job.id); root.mkdir(parents=True)
    intermediate = root / "intermediate.json"; intermediate.write_text(json.dumps({"envelope_version":"1.1","document":{"title":"测试资料","type":"ordinary_pdf"},"extraction_method":"mineru_text","blocks":[],"warnings":[]}), encoding="utf-8")
    candidate = root / "candidate.json"; candidate.write_text("<think>reasoning</think>\n```json\n" + json.dumps(final_candidate(), ensure_ascii=False) + "\n```", encoding="utf-8")
    job.artifact_paths = {"intermediate": str(intermediate), "candidate": str(candidate)}; job.last_safe_stage = "generated"; db_session.commit()
    class Never:
        def prepare(self, *args): raise AssertionError("parser reran")
        def run(self, *args): raise AssertionError("Dify reran")
    ProcessingPipeline(lambda: db_session, runtime_root, Never(), {"ordinary_pdf": Never()}).run(job.id)
    db_session.expire_all(); assert db_session.get(ProcessingJob, job.id).status == JobStatus.COMPLETED
