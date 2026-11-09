import importlib.util
import csv
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).parents[2]
FIXTURES = Path(__file__).parent / "fixtures"
SCRIPT = ROOT / "scripts" / "workflow" / "export-dify-results.py"
SPEC = importlib.util.spec_from_file_location("export_dify_context", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", [
    "envelope-1.1-scanned.json",
    "envelope-1.1-ordinary.json",
    "envelope-1.1-xmind.json",
])
def test_validate_envelope_accepts_all_1_1_source_types(name):
    assert MODULE.validate_envelope_1_1(load_fixture(name))["envelope_version"] == "1.1"


def test_validate_envelope_rejects_old_version_with_migration_message():
    envelope = load_fixture("envelope-1.1-scanned.json")
    envelope["envelope_version"] = "1.0"
    with pytest.raises(ValueError, match="1.1.*迁移"):
        MODULE.validate_envelope_1_1(envelope)


def test_validate_envelope_identifies_malformed_block_index():
    envelope = load_fixture("envelope-1.1-scanned.json")
    del envelope["blocks"][1]["source_context"]["printed_page"]
    with pytest.raises(ValueError, match="第 1 个块.*printed_page"):
        MODULE.validate_envelope_1_1(envelope)


def test_resolve_context_uses_title_block_and_ignores_model_source_override():
    envelope = load_fixture("envelope-1.1-scanned.json")
    card = {
        "source_block_index": 0,
        "supporting_block_indexes": [1, 1],
        "source": {"level": "N1", "page": 79, "display": "错误来源"},
    }
    context = MODULE.resolve_card_context(card, envelope)
    assert context.level == "N2"
    assert context.printed_page == 59
    assert context.pdf_page == 79
    assert context.supporting_block_indexes == (1,)


def test_partition_scanned_candidate_keeps_inferred_formal_and_unresolved_candidate():
    envelope = load_fixture("envelope-1.1-scanned.json")
    candidate = {
        "chunk_id": "chunk_0001",
        "cards": [
            make_card("～例A", 1),
            make_card("～例B", 2),
        ],
    }
    formal, review = MODULE.partition_scanned_candidate(candidate, envelope)
    assert formal["cards"][0]["source"]["display"] == "N2语法第60页"
    assert formal["cards"][0]["source"]["page"] == 60
    assert formal["cards"][0]["review"]["status"] == "needs_review"
    assert any("推断" in issue for issue in formal["cards"][0]["review"]["issues"])
    assert review["cards"][0]["source"]["page"] is None
    assert review["cards"][0]["audit"]["pdf_page"] == 81


def test_export_scanned_result_writes_valid_final_and_separate_unresolved_candidate(tmp_path):
    envelope_path = FIXTURES / "envelope-1.1-scanned.json"
    csv_path = tmp_path / "run.csv"
    final_path = tmp_path / "final.json"
    candidate_path = tmp_path / "review" / "candidate.json"
    model_output = {
        "chunk_id": "chunk_0001",
        "cards": [make_card("～場合", 0, example_ja="場合です。", surfaces=["場合"]), make_card("～例B", 2)],
    }
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["filename", "candidate"])
        writer.writeheader()
        writer.writerow({"filename": "synthetic.json", "candidate": json.dumps(model_output, ensure_ascii=False)})

    summary = MODULE.export_scanned_result(csv_path, envelope_path, final_path, candidate_path)

    final = json.loads(final_path.read_text(encoding="utf-8"))
    review = json.loads(candidate_path.read_text(encoding="utf-8"))
    assert summary == {"formal_cards": 1, "review_candidates": 1}
    assert final["schema_version"] == "1.2"
    assert final["cards"][0]["content"]["reading"] == "～ばあい"
    assert final["cards"][0]["content"]["usages"][0]["example"]["reading"] == "ばあいです。"
    assert final["cards"][0]["content"]["usages"][0]["example"]["highlights"][0]["surface"] == "場合"
    assert final["cards"][0]["source"]["display"] == "N2语法第59页"
    assert final["cards"][0]["source"]["page"] == 59
    assert final["cards"][0]["id"].startswith("card_")
    assert review["cards"][0]["source"]["page"] is None


def make_card(grammar, block_index, *, example_ja=None, surfaces=None):
    return {
        "source_block_index": block_index,
        "supporting_block_indexes": [],
        "content": {"grammar": grammar, "variants": [], "usages": [{"meaning": "合成含义", "connection": None, "collocations": [], "example": {"ja": example_ja, "zh": None, "grammar_matches": [{"surfaces": surfaces}] if surfaces else []}, "notes": None}]},
        "review": {"status": "ready", "issues": [], "extraction_method": "mineru_ocr"},
    }
