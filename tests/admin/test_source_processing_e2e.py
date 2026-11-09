import json
from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.processing_pipeline import ProcessingPipeline


class SyntheticAdapter:
    def prepare(self, job, source, root):
        root.mkdir(parents=True, exist_ok=True)
        context = {"level": None, "pdf_page": None, "printed_page": None, "page_image_ref": None, "page_detection": None}
        if job.document_type == "scanned_pdf":
            context = {"level": job.declared_level, "pdf_page": job.pdf_start, "printed_page": 59, "page_image_ref": "page-images/page.png", "page_detection": {"status": "detected", "raw_text": "59", "confidence": .9, "issues": ["合成复核提示"]}}
        document={"title":job.document_title,"type":job.document_type}
        if job.document_type == "scanned_pdf": document.update({"content_fingerprint":"sha256:test","declared_level":job.declared_level,"requested_pdf_pages":{"start":job.pdf_start,"end":job.pdf_end}})
        data = {"envelope_version":"1.1","document":document,"extraction_method":"mineru_ocr" if job.document_type=="scanned_pdf" else "mineru_text","blocks":[{"kind":"markdown_section","text":"～例","path":["～例"],"source_context":context}],"warnings":[]}
        path = root / "intermediate.json"; path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8"); return path


class SyntheticDify:
    def run(self, path, user):
        envelope = json.loads(path.read_text(encoding="utf-8")); kind = envelope["document"]["type"]
        meaning = None if kind == "scanned_pdf" else "合成含义"
        card = {"content":{"grammar":f"～{kind}","variants":[],"usages":[{"meaning":meaning,"connection":None,"collocations":[],"example":{"ja":None,"zh":None,"grammar_matches":[]},"notes":None}]},"review":{"status":"ready","issues":[],"extraction_method":envelope["extraction_method"]}}
        if kind == "scanned_pdf": card.update({"source_block_index":0,"supporting_block_indexes":[]})
        else: card["source"]={"display":envelope["document"]["title"],"document_title":envelope["document"]["title"],"document_type":kind,"level":None,"volume":None,"lesson":None,"page":None}
        return json.dumps({"chunk_id":"chunk_0001","cards":[card]}, ensure_ascii=False)


def test_three_source_upload_job_pipeline_and_card_visibility(runtime_root):
    settings = Settings.from_env(project_root=runtime_root)
    app = create_app(settings)
    with TestClient(app) as client:
        ids = []
        for kind, name in (("ordinary_pdf","普通.pdf"),("xmind","导图.xmind"),("scanned_pdf","扫描.pdf")):
            from test_processing_api import upload
            uploaded = upload(client,name,kind)
            payload={"source_file_id":uploaded["id"],"document_title":name.rsplit('.',1)[0],"document_type":kind,"pdf_start":79 if kind=="scanned_pdf" else None,"pdf_end":79 if kind=="scanned_pdf" else None,"declared_level":"N2" if kind=="scanned_pdf" else None}
            if kind == "xmind": payload["xmind_lesson_path"] = ["综合2", "第三课"]
            response=client.post("/api/processing-jobs",json=payload); assert response.status_code==200
            ids.append(response.json()["job"]["id"])
        adapters={kind:SyntheticAdapter() for kind in ("ordinary_pdf","xmind","scanned_pdf")}
        pipeline=ProcessingPipeline(app.state.session_factory,settings.generated_root,SyntheticDify(),adapters,settings.upload_root)
        for job_id in ids: pipeline.run(job_id)
        cards=client.get("/api/cards?page_size=20").json()
        assert cards["total"] == 3
        for item in cards["items"]:
            detail = client.get(f"/api/cards/{item['id']}").json()["draft_payload"]
            assert detail["content"]["reading"] == detail["content"]["grammar"]
            assert detail["content"]["usages"][0]["example"]["reading"] is None
            assert detail["content"]["usages"][0]["example"]["highlights"] == []
        scanned=next(item for item in cards["items"] if item["document_type"]=="scanned_pdf")
        assert scanned["issues"] and scanned["source_display"]=="N2语法第59页"
