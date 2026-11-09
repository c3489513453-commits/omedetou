import json
import subprocess
from types import SimpleNamespace

from omedetou_admin.source_adapters import ScannedPdfAdapter


def test_scanned_adapter_builds_page_context_and_keeps_declared_level(monkeypatch, tmp_path):
    source = tmp_path / "教材.pdf"
    source.write_bytes(b"%PDF synthetic")
    root = tmp_path / "job"
    monkeypatch.setattr("omedetou_admin.source_adapters._pdf_page_count", lambda _: 100)
    calls = []

    middle = {
        "pages": [
            {"page_idx": 78, "blocks": [
                {"type": "header", "bbox": [0.8, 0.01, 1, 0.08], "content": [{"type": "text", "content": "N1文法"}]},
                {"type": "text", "bbox": [0.1, 0.1, 0.9, 0.8], "content": [{"type": "text", "content": "152. ～例A\n说明"}]},
                {"type": "page_number", "bbox": [0.0, 0.9, 0.1, 1.0], "content": [{"type": "text", "content": "59"}]},
            ]},
            {"page_idx": 79, "blocks": [{"type": "text", "bbox": [0.1, 0.1, 0.9, 0.8], "content": [{"type": "text", "content": "153. ～例B\n说明"}]}]},
            {"page_idx": 80, "blocks": [
                {"type": "text", "bbox": [0.1, 0.1, 0.9, 0.8], "content": [{"type": "text", "content": "154. ～例C\n说明"}]},
                {"type": "page_number", "bbox": [0.9, 0.9, 1.0, 1.0], "content": [{"type": "text", "content": "61"}]},
            ]},
        ]
    }

    def runner(arguments, **kwargs):
        calls.append(arguments)
        output = root / "output" / "mineru" / "scanned_pdf" / "result"
        output.mkdir(parents=True)
        (output / "middle.json").write_text(json.dumps(middle, ensure_ascii=False), encoding="utf-8")
        return subprocess.CompletedProcess(arguments, 0, "", "")

    def renderer(_source, pages, destination):
        destination.mkdir(parents=True)
        for page in pages:
            (destination / f"pdf-page-{page:04d}.png").write_bytes(b"png")

    job = SimpleNamespace(document_title="N2教材", pdf_start=79, pdf_end=81, declared_level="N2", source_sha256="b" * 64)
    artifact = ScannedPdfAdapter(tmp_path, runner=runner, image_renderer=renderer).prepare(job, source, root)
    data = json.loads(artifact.read_text(encoding="utf-8"))

    assert calls[0][calls[0].index("-OutputFormat") + 1] == "middle_json"
    assert calls[0][calls[0].index("-Pages") + 1] == "79-81"
    assert [block["source_context"]["printed_page"] for block in data["blocks"]] == [59, 60, 61]
    assert data["blocks"][1]["source_context"]["page_detection"]["status"] == "inferred"
    assert all(block["source_context"]["level"] == "N2" for block in data["blocks"])
    assert all(block["source_context"]["page_image_ref"] for block in data["blocks"])
