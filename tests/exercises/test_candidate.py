import json

import pytest

from omedetou_exercises.candidate import parse_candidate


def candidate():
    return {
        "schema_version": "1.0", "suitability": "suitable", "target_highlight_group": 0,
        "answer_surface": "待った", "options": ["待った", "待つ", "待ち", "待って"],
        "analysis": {"dictionary_form": "待つ", "part_of_speech": "verb", "connection_form": "past_plain"},
        "question_reading": "さんじかんまったかいがあって、けしきをみられた。",
        "question_translation_zh": "等待三个小时没有白费，看到了景色。",
        "grammar_meaning_zh": "表示付出得到了回报。",
        "explanation": "动词た形接续。", "needs_review": False, "issues": [],
    }


def test_parse_candidate_accepts_plain_and_wrapped_json():
    raw = json.dumps(candidate(), ensure_ascii=False)
    assert parse_candidate(raw)["answer_surface"] == "待った"
    assert parse_candidate(f"```json\n{raw}\n```")["options"][0] == "待った"


def test_parse_candidate_accepts_deepseek_reasoning_before_json():
    raw = json.dumps(candidate(), ensure_ascii=False)
    response = f"<think>\n模型内部推理，不属于候选 JSON。\n</think>\n{raw}"

    assert parse_candidate(response)["answer_surface"] == "待った"


@pytest.mark.parametrize("mutation", [
    lambda item: item.__setitem__("answer_start", 3),
    lambda item: item.__setitem__("suitability", "maybe"),
    lambda item: item.__setitem__("options", ["待った"]),
    lambda item: item.__setitem__("extra", True),
    lambda item: item.update(needs_review=True, issues=[]),
])
def test_parse_candidate_rejects_invalid_contract(mutation):
    item = candidate(); mutation(item)
    with pytest.raises(ValueError):
        parse_candidate(json.dumps(item, ensure_ascii=False))
