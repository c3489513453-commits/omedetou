from __future__ import annotations

from dataclasses import dataclass

from omedetou_cards.reading import _get_tokenizer

from .types import CodepointRange, ExerciseIssue


@dataclass(frozen=True)
class MorphemeEvidence:
    surface: str
    dictionary_form: str
    normalized_form: str
    part_of_speech: tuple[str, ...]
    inflection_type: str | None
    inflection_form: str | None
    reading: str | None
    is_oov: bool
    start: int
    end: int


@dataclass(frozen=True)
class CandidateAnalysis:
    dictionary_form: str | None
    part_of_speech: str | None
    connection_form: str | None


def _known(value: str) -> str | None:
    return None if not value or value == "*" else value


def analyze_sentence(sentence: str) -> list[MorphemeEvidence]:
    result: list[MorphemeEvidence] = []
    cursor = 0
    for morpheme in _get_tokenizer().tokenize(sentence):
        surface = morpheme.surface()
        start, end = cursor, cursor + len(surface)
        pos = tuple(morpheme.part_of_speech())
        result.append(MorphemeEvidence(
            surface=surface,
            dictionary_form=morpheme.dictionary_form(),
            normalized_form=morpheme.normalized_form(),
            part_of_speech=pos,
            inflection_type=_known(pos[4] if len(pos) > 4 else ""),
            inflection_form=_known(pos[5] if len(pos) > 5 else ""),
            reading=_known(morpheme.reading_form()),
            is_oov=morpheme.is_oov(),
            start=start,
            end=end,
        ))
        cursor = end
    return result


def _english_pos(token: MorphemeEvidence) -> str:
    head = token.part_of_speech[0] if token.part_of_speech else ""
    return {"動詞": "verb", "名詞": "noun", "形容詞": "adjective", "助動詞": "auxiliary"}.get(head, head)


def _observed_form(tokens: list[MorphemeEvidence]) -> str | None:
    if any(token.dictionary_form == "た" and token.part_of_speech[0] == "助動詞" for token in tokens):
        return "past_plain"
    if tokens and tokens[0].surface == tokens[0].dictionary_form:
        return "dictionary"
    return None


def compare_analysis(
    candidate: CandidateAnalysis,
    evidence: list[MorphemeEvidence],
    answer_range: CodepointRange,
) -> tuple[ExerciseIssue, ...]:
    tokens = [token for token in evidence if token.start < answer_range.end and token.end > answer_range.start]
    lexical = next((token for token in tokens if token.part_of_speech and token.part_of_speech[0] in {"動詞", "名詞", "形容詞"}), tokens[0] if tokens else None)
    if lexical is None:
        return (ExerciseIssue("morphology_answer_missing", "答案范围没有对应的形态分析"),)
    issues: list[ExerciseIssue] = []
    if candidate.dictionary_form and candidate.dictionary_form != lexical.dictionary_form:
        issues.append(ExerciseIssue("morphology_lemma_mismatch", "Dify 原形与 Sudachi 明显不一致"))
    if candidate.part_of_speech and candidate.part_of_speech != _english_pos(lexical):
        issues.append(ExerciseIssue("morphology_pos_mismatch", "Dify 词性与 Sudachi 明显不一致"))
    observed = _observed_form(tokens)
    if candidate.connection_form and observed and candidate.connection_form != observed:
        issues.append(ExerciseIssue("morphology_form_mismatch", "Dify 接续形式与 Sudachi 明显不一致"))
    return tuple(issues)
