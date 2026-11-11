import copy
import json
import re

from jsonschema import Draft202012Validator

from .schema import load_schema
from .source import build_source
from .workflow_models import WorkflowError
from .highlights import resolve_grammar_matches


def _drop_misplaced_extraction_method(value) -> None:
    if isinstance(value, dict):
        value.pop("extraction_method", None)
        for child in value.values():
            _drop_misplaced_extraction_method(child)
    elif isinstance(value, list):
        for child in value:
            _drop_misplaced_extraction_method(child)


def _append_distinct_text(current, incoming):
    if not isinstance(incoming, str) or not incoming:
        return current
    if not isinstance(current, str) or not current:
        return incoming
    lines = current.splitlines()
    return current if incoming in lines else f"{current}\n{incoming}"


def _keep_first_example_group(example: dict) -> None:
    japanese = example.get("ja")
    matches = example.get("grammar_matches")
    if isinstance(japanese, str) and "\n" in japanese and isinstance(matches, list):
        # Locate against the complete model text before discarding other lines.
        # Equal surfaces in different examples cannot be filtered by membership.
        resolved = resolve_grammar_matches(japanese, matches)
        if not resolved.issues:
            first_end = len(japanese.splitlines()[0].encode("utf-16-le")) // 2
            first_groups = {item["group"] for item in resolved.highlights if item["end"] <= first_end}
            example["grammar_matches"] = [match for index, match in enumerate(matches) if index in first_groups]
    for language in ("ja", "zh"):
        value = example.get(language)
        if isinstance(value, str) and "\n" in value:
            example[language] = value.splitlines()[0].strip() or None
    first_ja = example.get("ja")
    matches = example.get("grammar_matches")
    if not isinstance(first_ja, str) or not isinstance(matches, list):
        return
    example["grammar_matches"] = [
        match for match in matches
        if isinstance(match, dict)
        and isinstance(match.get("surfaces"), list)
        and all(isinstance(surface, str) and surface in first_ja for surface in match["surfaces"])
    ]


def _escape_unquoted_inner_quotes(value: str) -> str:
    repaired = []
    in_string = False
    escaped = False
    for index, char in enumerate(value):
        if not in_string:
            repaired.append(char)
            if char == '"':
                in_string = True
            continue
        if escaped:
            repaired.append(char)
            escaped = False
            continue
        if char == "\\":
            repaired.append(char)
            escaped = True
            continue
        if char != '"':
            repaired.append(char)
            continue
        next_index = index + 1
        while next_index < len(value) and value[next_index].isspace():
            next_index += 1
        next_char = value[next_index] if next_index < len(value) else ""
        if not next_char or next_char in ",}]:":
            repaired.append(char)
            in_string = False
        else:
            repaired.append('\\"')
    return "".join(repaired)


def _merge_usages_split_only_by_examples(content: dict, document_type: str | None = None) -> None:
    usages = content.get("usages")
    if not isinstance(usages, list):
        return
    merged = []
    by_semantics = {}
    for usage in usages:
        if not isinstance(usage, dict):
            merged.append(usage)
            continue
        if document_type == "ordinary_pdf" and isinstance(usage.get("example"), dict):
            _keep_first_example_group(usage["example"])
        signature = json.dumps(
            {key: usage.get(key) for key in ("meaning", "connection", "collocations", "notes")},
            ensure_ascii=False,
            sort_keys=True,
        )
        existing = by_semantics.get(signature)
        if existing is None:
            by_semantics[signature] = usage
            merged.append(usage)
            continue
        existing_example = existing.get("example")
        incoming_example = usage.get("example")
        if not isinstance(existing_example, dict) or not isinstance(incoming_example, dict):
            merged.append(usage)
            continue
        if document_type == "ordinary_pdf":
            continue
        for language in ("ja", "zh"):
            existing_example[language] = _append_distinct_text(
                existing_example.get(language), incoming_example.get(language)
            )
        existing_matches = existing_example.get("grammar_matches")
        incoming_matches = incoming_example.get("grammar_matches")
        if isinstance(existing_matches, list) and isinstance(incoming_matches, list):
            existing_example["grammar_matches"] = existing_matches + copy.deepcopy(incoming_matches)
    content["usages"] = merged


def _clean_candidate_contract_noise(candidate: dict) -> dict:
    cards = candidate.get("cards")
    if not isinstance(cards, list):
        return candidate
    for card in cards:
        if not isinstance(card, dict):
            continue
        card.pop("extraction_method", None)
        for key, value in card.items():
            if key != "review":
                _drop_misplaced_extraction_method(value)
        source = card.get("source")
        if isinstance(source, dict) and source.get("display") is None:
            try:
                source["display"] = build_source(
                    source.get("document_type"), source.get("document_title"),
                    level=source.get("level"), volume=source.get("volume"),
                    lesson=source.get("lesson"), page=source.get("page"),
                )["display"]
            except (TypeError, ValueError):
                pass
        content = card.get("content")
        if isinstance(content, dict):
            grammar=content.get('grammar')
            if isinstance(grammar,str) and isinstance(source,dict):
                frequency=re.search(r'\s*[（(]\s*(?:频次|頻次|考过|考過)\s*[:：]?\s*(\d+)\s*次\s*[）)]',grammar)
                if frequency:
                    source.setdefault('exam_frequency',{'count':int(frequency.group(1)),'source_note':source.get('document_title') or '原资料标注'})
                    content['grammar']=(grammar[:frequency.start()]+grammar[frequency.end():]).strip()
            document_type = source.get("document_type") if isinstance(source, dict) else None
            _merge_usages_split_only_by_examples(content, document_type)
    return candidate


def extract_candidate_json(raw_output: str) -> dict:
    """Extract the JSON object from Dify reasoning/code-fence wrappers."""
    value = raw_output
    if "</think>" in value:
        value = value.split("</think>", 1)[1]
    value = value.strip()
    if value.startswith("```"):
        value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.IGNORECASE)
        value = re.sub(r"\s*```\s*$", "", value)
    start, end = value.find("{"), value.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Dify 输出中没有找到候选 JSON 对象")
    payload = value[start : end + 1]
    try:
        candidate = json.loads(payload)
    except json.JSONDecodeError:
        candidate = json.loads(_escape_unquoted_inner_quotes(payload))
    return _clean_candidate_contract_noise(candidate) if isinstance(candidate, dict) else candidate

def _schema() -> dict:
    final = load_schema()
    definitions = copy.deepcopy(final["$defs"])
    definitions['content']['properties']['reading'] = {'type': ['string', 'null'], 'minLength': 1}
    definitions["example"]["required"].append("grammar_matches")
    definitions["example"]["properties"]["grammar_matches"] = {}
    definitions["usage"]["properties"]["meaning"] = {
        "type": ["string", "null"],
        "minLength": 1,
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": ["chunk_id", "cards"],
        "properties": {
            "chunk_id": {"type": "string", "pattern": "^chunk_[0-9]{4,}$"},
            "cards": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["content", "source", "review"],
                    "properties": {
                        "content": {"$ref": "#/$defs/content"},
                        "source": {"$ref": "#/$defs/source"},
                        "review": {"$ref": "#/$defs/review"},
                    },
                },
            },
        },
        "$defs": definitions,
    }


def _path(parts) -> str:
    result = ""
    for part in parts:
        if isinstance(part, int):
            result += f"[{part}]"
        else:
            result += ("." if result else "") + str(part)
    return result or "$"


def check_candidate(raw_output: str, expected_chunk_id: str) -> tuple[dict | None, list[WorkflowError]]:
    try:
        data = json.loads(raw_output)
    except json.JSONDecodeError:
        return None, [WorkflowError("$", "输出必须是纯 JSON，不能包含 Markdown 或解释文字")]
    errors = [
        WorkflowError(_path(error.absolute_path), error.message)
        for error in Draft202012Validator(_schema()).iter_errors(data)
    ]
    if isinstance(data, dict) and data.get("chunk_id") != expected_chunk_id:
        errors.append(WorkflowError("chunk_id", "必须与输入分块一致"))
    if isinstance(data, dict):
        for card_index, card in enumerate(data.get("cards", [])):
            if not isinstance(card, dict):
                continue
            review = card.get("review") if isinstance(card.get("review"), dict) else {}
            content = card.get("content") if isinstance(card.get("content"), dict) else {}
            for usage_index, usage in enumerate(content.get("usages", [])):
                if isinstance(usage, dict) and usage.get("meaning") is None and review.get("status") != "needs_review":
                    errors.append(WorkflowError(
                        f"cards[{card_index}].content.usages[{usage_index}].meaning",
                        "缺失含义的候选必须进入 needs_review 并说明问题",
                    ))
                if not isinstance(usage, dict):
                    continue
                matches = (usage.get("example") or {}).get("grammar_matches") if isinstance(usage.get("example"), dict) else None
                if isinstance(matches, list):
                    for match_index, match in enumerate(matches):
                        if isinstance(match, dict) and any(key in match for key in ("start", "end", "group")):
                            errors.append(WorkflowError(
                                f"cards[{card_index}].content.usages[{usage_index}].example.grammar_matches[{match_index}]",
                                "grammar_matches 不得包含 start、end 或 group",
                            ))
    errors.sort(key=lambda error: (error.path, error.message))
    return (None, errors) if errors else (data, [])
