import json
import zipfile

from omedetou_cards.mineru_markdown import prepare_mineru_markdown
from omedetou_cards.xmind import prepare_xmind


def test_ordinary_pdf_uses_envelope_1_1_with_complete_empty_context():
    result = prepare_mineru_markdown(
        "# ～わけではない\n并不是……",
        {"title": "第三册12课重点语法", "type": "ordinary_pdf"},
        "mineru_text",
    ).to_dict()

    assert result["envelope_version"] == "1.1"
    assert result["blocks"][0]["source_context"] == {
        "level": None,
        "pdf_page": None,
        "printed_page": None,
        "page_image_ref": None,
        "page_detection": None,
    }


def test_xmind_uses_envelope_1_1_with_complete_empty_context(tmp_path):
    source = tmp_path / "第三册第12课.xmind"
    content = [{"rootTopic": {"title": "第三册", "children": {"attached": [{"title": "第12课"}]}}}]
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("content.json", json.dumps(content, ensure_ascii=False))

    result = prepare_xmind(source).to_dict()

    assert result["envelope_version"] == "1.1"
    assert result["extraction_method"] == "xmind_tree"
    assert all("source_context" in block for block in result["blocks"])
