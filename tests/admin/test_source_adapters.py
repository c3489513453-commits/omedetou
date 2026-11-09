import json
import subprocess
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from omedetou_admin import source_adapters
from omedetou_admin.source_adapters import OrdinaryPdfAdapter, XMindAdapter, validate_pdf_range


def job(**changes):
    values = {"document_title": "测试资料", "pdf_start": None, "pdf_end": None, "source_sha256": "a" * 64, "xmind_lesson_path": None}
    values.update(changes)
    return SimpleNamespace(**values)


def test_text_pdf_preserves_native_examples_in_selected_pages_without_ocr_loss(monkeypatch, tmp_path):
    source = tmp_path / "text.pdf"
    source.write_bytes(b"placeholder")
    text = "～を通して\n含义：通过。\n接续：名词＋を通して\n例句：彼は実験を通してその仮説が正しいことを確認した。\n（他通过实验确认了假说。）"
    pages = [SimpleNamespace(extract_text=lambda: "不应包含的首页"), SimpleNamespace(extract_text=lambda: text)]
    monkeypatch.setattr(source_adapters, "PdfReader", lambda _: SimpleNamespace(pages=pages))
    def no_ocr(*args, **kwargs):
        pytest.fail("Readable native text must not be replaced by lossy OCR")
    artifact = OrdinaryPdfAdapter(tmp_path, runner=no_ocr).prepare(job(pdf_start=2, pdf_end=2), source, tmp_path / "job")
    payload = json.loads(artifact.read_text(encoding="utf-8"))
    combined = "\n".join(block["text"] for block in payload["blocks"])
    assert "実験を通して" in combined and "不应包含的首页" not in combined


@pytest.mark.parametrize("native", ["", "例句" * 40 + "\ufffd", "例句" * 40 + "\ue001"])
def test_missing_or_corrupt_text_layer_keeps_real_ocr_fallback(monkeypatch, tmp_path, native):
    source = tmp_path / "scan.pdf"
    source.write_bytes(b"placeholder")
    monkeypatch.setattr(source_adapters, "PdfReader", lambda _: SimpleNamespace(pages=[SimpleNamespace(extract_text=lambda: native)]))
    calls = []
    root = tmp_path / "job"
    def ocr(arguments, **kwargs):
        calls.append(arguments)
        root.mkdir(parents=True)
        (root / "scan.md").write_text("# 扫描识别正文", encoding="utf-8")
        return subprocess.CompletedProcess(arguments, 0, "", "")
    artifact = OrdinaryPdfAdapter(tmp_path, runner=ocr).prepare(job(), source, root)
    assert calls and "扫描识别正文" in artifact.read_text(encoding="utf-8")



def test_custom_image_conversion_is_a_real_pdf_and_word_extracts_real_text(tmp_path):
    import io
    from PIL import Image
    from pypdf import PdfReader
    from omedetou_admin.api.textbooks import prepare_upload
    output = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(output, format="PNG")
    filename, converted, media, document_type = prepare_upload("教材.png", output.getvalue())
    assert filename == "教材.pdf" and media == "application/pdf" and document_type == "ordinary_pdf"
    assert len(PdfReader(io.BytesIO(converted)).pages) == 1
    word = tmp_path / "教材.docx"
    with zipfile.ZipFile(word, "w") as archive:
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>～例：真实的日语资料</w:t></w:r></w:p></w:body></w:document>')
    prepare_upload(word.name, word.read_bytes())
    artifact = OrdinaryPdfAdapter(tmp_path).prepare(job(), word, tmp_path / "word-job")
    data = json.loads(artifact.read_text(encoding="utf-8"))
    assert any("真实的日语资料" in block["text"] for block in data["blocks"])


def test_pdf_range_is_one_based_and_rejects_pages_outside_document(monkeypatch, tmp_path):
    source = tmp_path / "日语 教材.pdf"
    source.write_bytes(b"%PDF synthetic")
    monkeypatch.setattr(source_adapters, "_pdf_page_count", lambda _: 12)

    assert validate_pdf_range(source, 2, 6) == 12
    with pytest.raises(ValueError, match="12.*13"):
        validate_pdf_range(source, 2, 13)


def test_pdf_page_count_does_not_depend_on_external_pdfinfo(monkeypatch, tmp_path):
    source = tmp_path / "one-page.pdf"
    source.write_bytes(
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 10 10]>>endobj\n"
        b"xref\n0 4\n0000000000 65535 f \n"
        b"0000000009 00000 n \n0000000056 00000 n \n0000000111 00000 n \n"
        b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n"
    )

    def missing_pdfinfo(*args, **kwargs):
        raise FileNotFoundError(2, "系统找不到指定的文件")

    monkeypatch.setattr(source_adapters.subprocess, "run", missing_pdfinfo)

    assert source_adapters._pdf_page_count(source) == 1


def test_ordinary_pdf_uses_argument_array_and_keeps_one_based_selected_pages(monkeypatch, tmp_path):
    source = tmp_path / "日语 教材.pdf"
    source.write_bytes(b"%PDF synthetic")
    root = tmp_path / "job-1"
    calls = []
    monkeypatch.setattr(source_adapters, "_pdf_page_count", lambda _: 12)

    def runner(arguments, **kwargs):
        calls.append(arguments)
        output = root / "output" / "mineru" / "ordinary_pdf" / "result"
        output.mkdir(parents=True)
        (output / "result.md").write_text("# ～例\n含义", encoding="utf-8")
        return subprocess.CompletedProcess(arguments, 0, "", "")

    artifact = OrdinaryPdfAdapter(project_root=tmp_path, runner=runner).prepare(
        job(pdf_start=2, pdf_end=6), source, root
    )
    arguments = calls[0]
    assert isinstance(arguments, list)
    assert arguments[arguments.index("-Pages") + 1] == "2-6"
    assert arguments[arguments.index("-ContentSha256") + 1] == "a" * 64
    assert json.loads(artifact.read_text(encoding="utf-8"))["envelope_version"] == "1.1"
    assert artifact.is_relative_to(root)


def test_ordinary_pdf_all_pages_uses_all_and_requires_exactly_one_markdown(monkeypatch, tmp_path):
    source = tmp_path / "book.pdf"
    source.write_bytes(b"%PDF synthetic")
    root = tmp_path / "job-2"
    calls = []
    monkeypatch.setattr(source_adapters, "_pdf_page_count", lambda _: 3)

    def runner(arguments, **kwargs):
        calls.append(arguments)
        root.mkdir(parents=True, exist_ok=True)
        return subprocess.CompletedProcess(arguments, 0, "", "")

    with pytest.raises(ValueError, match="Markdown"):
        OrdinaryPdfAdapter(project_root=tmp_path, runner=runner).prepare(job(), source, root)
    assert calls[0][calls[0].index("-Pages") + 1] == "all"


def test_xmind_bypasses_mineru_and_writes_contained_envelope(tmp_path):
    source = tmp_path / "第三册.xmind"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("content.json", json.dumps([{"rootTopic": {"title": "第三册"}}], ensure_ascii=False))
    calls = []
    artifact = XMindAdapter(runner=lambda *args, **kwargs: calls.append(args)).prepare(job(), source, tmp_path / "job-x")

    assert calls == []
    data = json.loads(artifact.read_text(encoding="utf-8"))
    assert data["document"] == {"title": "测试资料", "type": "xmind"}
    assert data["extraction_method"] == "xmind_tree"
    assert artifact.is_relative_to(tmp_path / "job-x")


def test_xmind_adapter_only_writes_selected_lesson(tmp_path):
    source = tmp_path / "综合2.xmind"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("content.json", json.dumps([{"rootTopic": {"title": "综合2", "children": {"attached": [
            {"title": "第三课", "children": {"attached": [{"title": "语法A"}]}},
            {"title": "第四课", "children": {"attached": [{"title": "语法B"}]}},
        ]}}}], ensure_ascii=False))
    artifact = XMindAdapter().prepare(
        job(document_title="综合2 第四课", xmind_lesson_path=["综合2", "第四课"]), source, tmp_path / "job-lesson"
    )
    data = json.loads(artifact.read_text(encoding="utf-8"))
    assert [block["text"] for block in data["blocks"]] == ["第四课", "语法B"]
