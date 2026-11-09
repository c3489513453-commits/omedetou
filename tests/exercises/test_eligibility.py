import copy
import json
from pathlib import Path
from types import SimpleNamespace

from omedetou_exercises.eligibility import eligible_usage, match_usage
from omedetou_exercises.fingerprints import fingerprint_source


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


def card(payload, *, published=True):
    return SimpleNamespace(
        id=payload["id"], draft_payload=payload,
        published_payload=payload if published else None,
    )


def payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cards"][0]


def test_only_published_payload_is_eligible():
    assert eligible_usage(card(payload()), 0).eligible
    assert not eligible_usage(card(payload(), published=False), 0).eligible


def test_empty_connection_example_or_untrusted_highlights_are_ineligible():
    for mutation in ("connection", "example", "highlights"):
        item = payload()
        usage = item["content"]["usages"][0]
        if mutation == "connection": usage["connection"] = " "
        if mutation == "example": usage["example"]["ja"] = ""
        if mutation == "highlights": usage["example"]["highlights"] = []
        assert not eligible_usage(card(item), 0).eligible


def test_fingerprints_ignore_unrelated_fields_but_track_generation_fields():
    original = payload()
    baseline = fingerprint_source(original, 0)
    for field, value in (("meaning", "新含义"), ("notes", "新备注"), ("collocations", ["固定搭配"])):
        changed = copy.deepcopy(original)
        changed["content"]["usages"][0][field] = value
        assert fingerprint_source(changed, 0) == baseline
    changed = copy.deepcopy(original)
    changed["content"]["usages"][0]["connection"] = "动词た形＋甲斐がある"
    assert fingerprint_source(changed, 0) != baseline


def test_usage_reorder_matches_unique_content_and_duplicate_is_ambiguous():
    original = payload()
    source = fingerprint_source(original, 0)
    reordered = copy.deepcopy(original)
    first = reordered["content"]["usages"][0]
    reordered["content"]["usages"] = [reordered["content"]["usages"][1], first]
    assert match_usage(source, reordered) == (1,)
    reordered["content"]["usages"].append(copy.deepcopy(first))
    assert match_usage(source, reordered) == (1, 2)
