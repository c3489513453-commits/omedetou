import importlib.util
import csv
import json
from pathlib import Path


SCRIPT = Path(__file__).parents[2] / "scripts" / "workflow" / "export-dify-results.py"
SPEC = importlib.util.spec_from_file_location("export_dify_results", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_clean_display_text_removes_only_leading_number_and_full_wrapper():
    assert MODULE.clean_display_text("6、抜き") == "抜き"
    assert MODULE.clean_display_text("①、昨日は雨でした。") == "昨日は雨でした。"
    assert MODULE.clean_display_text("（地震以后，人们努力生存。)") == "地震以后，人们努力生存。"
    assert MODULE.clean_display_text("表示（强调）语气。") == "表示（强调）语气。"
    assert MODULE.clean_display_text("（条件）なら") == "（条件）なら"


def test_normalize_candidate_cleans_grammar_meaning_and_examples():
    candidate = {
        "chunk_id": "chunk_0001",
        "cards": [{
            "content": {
                "grammar": "6、抜き",
                "variants": [],
                "usages": [{
                    "meaning": "（表示省略某项内容。)",
                    "connection": "名词（普通形）+抜き",
                    "collocations": [],
                    "example": {"ja": "①、朝食抜きで出かけた。", "zh": "（没吃早饭就出门了。)"},
                    "notes": None,
                }],
            },
            "source": {},
            "review": {"status": "ready", "issues": []},
        }],
    }

    normalized = MODULE.normalize_candidate(candidate)
    card = normalized["cards"][0]
    usage = card["content"]["usages"][0]
    assert card["content"]["grammar"] == "抜き"
    assert usage["meaning"] == "表示省略某项内容。"
    assert usage["connection"] == "名词（普通形）+抜き"
    assert usage["example"] == {"ja": "朝食抜きで出かけた。", "zh": "没吃早饭就出门了。", "grammar_matches": []}


def test_build_combined_document_preserves_xmind_document_identity():
    combined = MODULE.build_combined_document(
        [{"title": "综合2知识点", "type": "xmind"}],
        [{"id": "xmind-card"}],
        "2026-09-29T12:00:00+08:00",
    )

    assert combined["document"] == {"title": "综合2知识点", "type": "xmind"}
    assert combined["cards"] == [{"id": "xmind-card"}]


def test_normalize_sources_uses_envelope_document_identity():
    candidate = {
        "cards": [{
            "source": {
                "display": "综合2 > 第一课 > てから",
                "document_title": "综合2",
                "document_type": "ordinary_pdf",
                "volume": "综合2",
                "lesson": "第一课",
            }
        }]
    }

    MODULE.normalize_sources(candidate, {"title": "综合2知识点", "type": "xmind"})

    assert candidate["cards"][0]["source"]["document_title"] == "综合2知识点"
    assert candidate["cards"][0]["source"]["document_type"] == "xmind"


def test_export_candidate_preview_writes_clean_dify_json_without_final_schema(tmp_path):
    csv_path = tmp_path / "runs.csv"
    output_path = tmp_path / "preview.json"
    raw = {
        "chunk_id": "chunk_0001",
        "cards": [{
            "content": {
                "grammar": "4、～いかんだ",
                "variants": [],
                "usages": [{
                    "meaning": "表示取决于前项",
                    "connection": "名十いかんだ",
                    "collocations": [],
                    "example": {"ja": "△試合の結果はいかんだ。", "zh": "（比赛结果取决于此。)"},
                    "notes": None,
                }],
            },
            "source": {"document_type": "scanned_pdf", "level": None, "page": None},
            "review": {"status": "needs_review", "issues": ["缺少页码"]},
        }],
    }
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["filename", "candidate"])
        writer.writeheader()
        writer.writerow({"filename": "扫描.txt", "candidate": json.dumps(raw, ensure_ascii=False)})

    MODULE.export_candidate_preview(csv_path, output_path)

    preview = json.loads(output_path.read_text(encoding="utf-8"))
    assert preview["chunk_id"] == "chunk_0001"
    assert preview["cards"][0]["content"]["grammar"] == "～いかんだ"
    assert preview["cards"][0]["content"]["usages"][0]["example"]["zh"] == "比赛结果取决于此。"
    assert preview["cards"][0]["source"]["page"] is None
