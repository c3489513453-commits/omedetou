from pathlib import Path

import yaml


DSL = Path(__file__).parents[2] / "dify" / "connection-exercise-generation-v1.yml"
PROMPT = Path(__file__).parents[2] / "prompts" / "connection-exercise-generation-v1.md"


def test_connection_workflow_is_independent_and_has_no_offsets_or_secrets():
    data = yaml.safe_load(DSL.read_text(encoding="utf-8"))
    assert data["kind"] == "app"
    assert data["version"] == "0.6.0"
    assert data["app"]["name"] == "接续练习生成 v1"
    assert data["app"]["mode"] == "workflow"
    text = DSL.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
    assert "target_highlight_group" in text
    assert "三个干扰项" in text
    assert "needs_review" in text
    assert "不得输出 start/end" in text
    assert "api_key" not in text.lower()


def test_connection_llm_node_declares_installed_model_provider():
    data = yaml.safe_load(DSL.read_text(encoding="utf-8"))
    llm = next(node for node in data["workflow"]["graph"]["nodes"] if node["data"]["type"] == "llm")
    assert llm["data"]["model"] == {
        "provider": "langgenius/deepseek/deepseek",
        "name": "deepseek-flash",
        "mode": "chat",
        "completion_params": {"temperature": 0.1},
    }


def test_connection_llm_node_declares_required_context_used_by_prompt():
    data = yaml.safe_load(DSL.read_text(encoding="utf-8"))
    llm = next(node for node in data["workflow"]["graph"]["nodes"] if node["data"]["type"] == "llm")
    assert llm["data"]["context"] == {"enabled": True, "variable_selector": ["start", "example_ja"]}
    assert "{{#context#}}" in "\n".join(item["text"] for item in llm["data"]["prompt_template"])


def test_connection_workflow_passes_every_generation_input_to_the_llm():
    data = yaml.safe_load(DSL.read_text(encoding="utf-8"))
    llm = next(node for node in data["workflow"]["graph"]["nodes"] if node["data"]["type"] == "llm")
    prompt = "\n".join(item["text"] for item in llm["data"]["prompt_template"])

    for variable in (
        "card_id", "source_usage_key", "grammar", "connection", "example_ja",
        "example_reading", "example_zh", "grammar_meaning_zh", "grammar_highlights", "morphology",
    ):
        assert f"{{{{#start.{variable}#}}}}" in prompt


def test_connection_workflow_requests_the_candidate_schema_consumed_by_backend():
    data = yaml.safe_load(DSL.read_text(encoding="utf-8"))
    llm = next(node for node in data["workflow"]["graph"]["nodes"] if node["data"]["type"] == "llm")
    prompt = "\n".join(item["text"] for item in llm["data"]["prompt_template"])

    for field in (
        '"schema_version"', '"suitability"', '"target_highlight_group"',
        '"answer_surface"', '"options"', '"analysis"', '"dictionary_form"',
        '"part_of_speech"', '"connection_form"', '"explanation"',
        '"question_reading"', '"question_translation_zh"', '"grammar_meaning_zh"',
        '"needs_review"', '"issues"',
    ):
        assert field in prompt
    assert "answer_surface 必须是语法高亮之前" in prompt
    assert "努力した" in prompt


def test_connection_workflow_exposes_candidate_json_as_a_string_output():
    data = yaml.safe_load(DSL.read_text(encoding="utf-8"))
    end = next(node for node in data["workflow"]["graph"]["nodes"] if node["data"]["type"] == "end")
    assert end["data"]["outputs"] == [{
        "variable": "candidate_json",
        "value_type": "string",
        "value_selector": ["llm", "text"],
    }]
