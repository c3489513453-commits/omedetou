from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Sequence

from .morphology import CandidateAnalysis, MorphemeEvidence, compare_analysis
from .schema import validate_exercise
from .types import CodepointRange, ExerciseIssue


@dataclass(frozen=True)
class ExerciseSource:
    card_id: str
    source_usage_key: str
    usage_index: int
    card_version: int
    grammar: str
    connection: str
    sentence: str
    sentence_reading: str | None
    sentence_translation_zh: str | None
    grammar_meaning_zh: str | None
    highlights: list[dict[str, Any]]
    fingerprints: dict[str, str]


@dataclass(frozen=True)
class FinalizationResult:
    document: dict | None
    issues: tuple[ExerciseIssue, ...]

    @property
    def valid(self) -> bool:
        return self.document is not None and not any(issue.blocking for issue in self.issues)


def utf16_offset(text: str, codepoint_index: int) -> int:
    return len(text[:codepoint_index].encode("utf-16-le")) // 2


def _utf16_boundaries(text: str) -> dict[int, int]:
    return {utf16_offset(text, index): index for index in range(len(text) + 1)}


def utf16_slice(text: str, start: int, end: int) -> str | None:
    boundaries = _utf16_boundaries(text)
    if start not in boundaries or end not in boundaries:
        return None
    return text[boundaries[start]:boundaries[end]]


def _normalized_option(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def _occurrences(text: str, surface: str, limit: int) -> list[CodepointRange]:
    found: list[CodepointRange] = []
    cursor = 0
    while True:
        start = text.find(surface, cursor, limit)
        if start < 0:
            return found
        found.append(CodepointRange(start, start + len(surface)))
        cursor = start + 1


def _issue(code: str, message: str, *, blocking: bool = True) -> ExerciseIssue:
    return ExerciseIssue(code, message, blocking)


def _connection_core_prefix(grammar):
    parts=re.split(r'[+＋]',grammar,maxsplit=1)
    if len(parts)!=2 or not re.search(r'名[词詞]|动词|動詞|用言|形容|普通形|简体|簡体|连体|連体',parts[0]):return None
    core=parts[1].strip().lstrip('～〜~ ')
    return core[:2] if core else None


def connection_prompt_highlights(grammar, sentence, highlights):
    """Project connection-specific highlights without altering knowledge-card data."""
    prefix=_connection_core_prefix(grammar)
    result=[dict(item) for item in highlights]
    if not prefix:return result
    boundaries=_utf16_boundaries(sentence)
    seen=set()
    for item in result:
        group=item.get('group')
        if group in seen:continue
        seen.add(group)
        start,end=boundaries.get(item['start']),boundaries.get(item['end'])
        if start is None or end is None:continue
        surface=sentence[start:end];at=surface.find(prefix)
        if at>0 and surface.find(prefix,at+1)<0:
            item['start']=utf16_offset(sentence,start+at);item['surface']=sentence[start+at:end]
    return result


def finalize_candidate(
    source: ExerciseSource,
    candidate: dict,
    morphology: Sequence[MorphemeEvidence],
    *,
    workflow_version: str = "connection-exercise-v1",
) -> FinalizationResult:
    issues: list[ExerciseIssue] = []
    group = candidate.get("target_highlight_group")
    target = [item for item in source.highlights if item.get("group") == group]
    if not target:
        return FinalizationResult(None, (_issue("target_group_missing", "目标语法高亮 group 不存在"),))
    boundaries = _utf16_boundaries(source.sentence)
    group_start_utf16 = min(item["start"] for item in target)
    if group_start_utf16 not in boundaries:
        return FinalizationResult(None, (_issue("highlight_range_invalid", "语法高亮不在 UTF-16 字符边界"),))
    group_start = boundaries[group_start_utf16]
    answer = candidate.get("answer_surface")
    if not isinstance(answer, str) or not answer or "\n" in answer or "\r" in answer:
        return FinalizationResult(None, (_issue("answer_invalid", "答案必须是单行非空文本"),))
    locations = _occurrences(source.sentence, answer, group_start)
    line = source.sentence.count("\n", 0, group_start)
    locations = [item for item in locations if source.sentence.count("\n", 0, item.start) == line]
    adjusted=False
    if not locations:
        projected=connection_prompt_highlights(source.grammar,source.sentence,target)
        if projected and projected[0]['start']>group_start_utf16:
            operand_end=boundaries.get(projected[0]['start'])
            if operand_end is not None and source.sentence[group_start:operand_end]==answer:
                locations=[CodepointRange(group_start,operand_end)];target=projected;adjusted=True
        if not locations:
            return FinalizationResult(None, (_issue("answer_missing_before_grammar", "接续答案无法定位：请检查例句、高亮与所选语法是否匹配"),))
    if len(locations) != 1:
        return FinalizationResult(None, (_issue("answer_ambiguous", "答案在语法实例之前无法唯一定位"),))
    location = locations[0]
    answer_start, answer_end = utf16_offset(source.sentence, location.start), utf16_offset(source.sentence, location.end)
    for highlight in source.highlights:
        if adjusted and highlight.get('group')==group and highlight['start']==group_start_utf16:continue
        if answer_start < highlight["end"] and answer_end > highlight["start"]:
            return FinalizationResult(None, (_issue("answer_highlight_overlap", "答案范围与语法高亮重叠"),))

    options = candidate.get("options", [])
    normalized = [_normalized_option(item) for item in options if isinstance(item, str)]
    if len(options) != 4 or len(normalized) != 4 or any(not item for item in normalized):
        issues.append(_issue("option_invalid", "必须提供四个非空选项"))
    elif len(set(normalized)) != 4:
        issues.append(_issue("option_duplicate", "选项规范化后不得重复"))
    normalized_answer = _normalized_option(answer)
    matches = [index for index, item in enumerate(normalized) if item == normalized_answer]
    if len(matches) != 1:
        issues.append(_issue("correct_option_missing" if not matches else "correct_option_ambiguous", "正确答案必须唯一存在于选项中"))
    if issues:
        return FinalizationResult(None, tuple(issues))

    analysis = candidate.get("analysis", {})
    morphology_issues = compare_analysis(
        CandidateAnalysis(analysis.get("dictionary_form"), analysis.get("part_of_speech"), analysis.get("connection_form")),
        list(morphology), location,
    )
    issues.extend(ExerciseIssue(item.code, item.message, False) for item in morphology_issues)
    issues.extend(_issue("dify_review", message, blocking=False) for message in candidate.get("issues", []))
    before, after = source.sentence[:location.start], source.sentence[location.end:]
    if before + answer + after != source.sentence:
        return FinalizationResult(None, (_issue("sentence_reconstruction_failed", "挖空后无法精确重建原句"),))
    exercise_digest = hashlib.sha256(f"{source.source_usage_key}:{source.fingerprints}:{workflow_version}".encode()).hexdigest()[:12]
    option_items = [{"id": f"option_{index + 1}", "text": text} for index, text in enumerate(options)]
    question_reading = source.sentence_reading or candidate.get("question_reading")
    question_translation_zh = source.sentence_translation_zh or candidate.get("question_translation_zh")
    grammar_meaning_zh = source.grammar_meaning_zh or candidate.get("grammar_meaning_zh")
    if not all(isinstance(value, str) and value.strip() for value in (question_reading, question_translation_zh, grammar_meaning_zh)):
        return FinalizationResult(None, (_issue("learning_fields_missing", "例句 reading、中文翻译和语法意思不能为空"),))
    document = {
        "schema_version": "1.0", "exercise_id": f"exercise_{exercise_digest}", "exercise_type": "connection_choice",
        "source": {"card_id": source.card_id, "source_usage_key": source.source_usage_key, "usage_index": source.usage_index, "card_version": source.card_version, **source.fingerprints},
        "grammar": source.grammar, "connection": source.connection, "grammar_meaning_zh": grammar_meaning_zh,
        "question": {"original_sentence": source.sentence, "reading": question_reading, "translation_zh": question_translation_zh, "grammar_highlights": [dict(item) for item in target], "sentence_before": before, "sentence_after": after, "answer_surface": answer, "answer_start": answer_start, "answer_end": answer_end, "target_highlight_group": group},
        "options": option_items, "correct_option_id": f"option_{matches[0] + 1}",
        "analysis": analysis, "explanation": candidate["explanation"],
        "generation": {"method": "dify_connection_exercise", "workflow_version": workflow_version, "generated_at": datetime.now().astimezone().isoformat(timespec="seconds")},
        "review": {"status": "needs_review", "issues": [item.message for item in issues]},
    }
    validate_exercise(document)
    return FinalizationResult(document, tuple(issues))
