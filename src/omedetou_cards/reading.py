from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any


_KANJI_RE = re.compile(
    r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
    r"\U00020000-\U0002fa1f\U00030000-\U000323af]"
)
_KATAKANA_RE = re.compile(r"[\u30a0-\u30ff\u31f0-\u31ff]")
_OPTIONAL_KANA_RE = re.compile(r"[（(]([\u3040-\u309f\u30a0-\u30ff]+)[）)]")
_STRUCTURE_RE = re.compile(r"[～＋+／/]")
_SUSPICIOUS_OCR_RE = re.compile(r"[\ufffd\u0000-\u0008\u000b\u000c\u000e-\u001f]")
_UNEXPECTED_LATIN_RE = re.compile(r"[A-Za-zＡ-Ｚａ-ｚ]")
_AMBIGUOUS_SURFACES = frozenset({"生", "上", "下", "間", "方", "何"})
_CLASSICAL_PATTERNS = ("言わずもがな", "如何", "べからず", "まじ")


@dataclass(frozen=True)
class ReadingIssue:
    code: str
    message: str


@dataclass(frozen=True)
class ReadingResult:
    value: str | None
    issues: tuple[ReadingIssue, ...] = ()


@lru_cache(maxsize=1)
def _get_tokenizer():
    from sudachipy import dictionary

    return dictionary.Dictionary().tokenizer()


def _katakana_to_hiragana(text: str) -> str:
    converted: list[str] = []
    for character in text:
        codepoint = ord(character)
        if 0x30A1 <= codepoint <= 0x30F6:
            converted.append(chr(codepoint - 0x60))
        else:
            converted.append(character)
    return "".join(converted)


def _issue(code: str, message: str) -> ReadingIssue:
    return ReadingIssue(code=code, message=message)


def generate_reading(
    text: str | None,
    *,
    expand_optional_sounds: bool = False,
    _tokenizer: Any | None = None,
) -> ReadingResult:
    if text is None:
        return ReadingResult(None)

    source = _OPTIONAL_KANA_RE.sub(r"\1", text) if expand_optional_sounds else text
    issues: list[ReadingIssue] = []
    if not source.strip():
        return ReadingResult(source, (_issue("empty_reading", "reading 为空"),))
    if _SUSPICIOUS_OCR_RE.search(source):
        issues.append(_issue("suspicious_ocr", "文本包含可疑 OCR 字符，请人工复核 reading"))
    if _UNEXPECTED_LATIN_RE.search(source):
        issues.append(_issue("unexpected_script", "日文文本包含拉丁字母，请人工复核 reading"))
    if any(pattern in source for pattern in _CLASSICAL_PATTERNS):
        issues.append(_issue("classical_expression", "文本包含古典表达，请人工确认 reading"))

    if not _KANJI_RE.search(source):
        return ReadingResult(source, tuple(issues))

    tokenizer = _tokenizer or _get_tokenizer()
    output: list[str] = []
    for morpheme in tokenizer.tokenize(source):
        surface = morpheme.surface()
        if not _KANJI_RE.search(surface):
            output.append(surface)
            continue
        if surface in _AMBIGUOUS_SURFACES:
            issues.append(_issue("ambiguous_reading", f"“{surface}”存在多个常见读音，请人工确认"))
        if _KATAKANA_RE.search(surface):
            output.append(surface)
            issues.append(_issue("mixed_script_alignment", f"“{surface}”同时包含片假名和汉字，无法可靠对齐"))
            continue
        reading = morpheme.reading_form()
        if morpheme.is_oov() or not reading or reading == "*" or _KANJI_RE.search(reading):
            output.append(surface)
            issues.append(_issue("oov_kanji", f"“{surface}”没有可靠的词典读音"))
            continue
        output.append(_katakana_to_hiragana(reading))

    value = "".join(output)
    if _KANJI_RE.search(value):
        issues.append(_issue("residual_kanji", "生成的 reading 中仍残留汉字"))
    if _STRUCTURE_RE.findall(source) != _STRUCTURE_RE.findall(value):
        issues.append(_issue("structure_mismatch", "生成 reading 时语法结构符号发生变化"))
    return ReadingResult(value, tuple(dict.fromkeys(issues)))


_CONNECTION_LABELS = frozenset({
    '名词','名詞','动词','動詞','形容词','形容詞','形容动词','形容動詞','い形容詞','な形容詞',
    'い形容词','な形容词','简体句','簡体句','简体文','簡体文','语法简体句','語法簡体句',
    '普通形','普通体','動詞辞書形','动词辞书形','動詞ない形','动词ない形','動詞た形','动词た形',
    '動詞て形','动词て形','連体形','连体形','連用形','连用形','動詞ます形','动词ます形',
})
_TITLE_ANNOTATIONS = frozenset({'惯用句','慣用句','惯用表达','慣用表現','书面语','書き言葉','口语','口語','形','色','性质','性質'})


def grammar_pronunciation_text(text: str | None) -> str | None:
    if text is None:return None
    def remove_annotation(match):
        words=[word.strip() for word in re.split(r'[、，,・/／\s]+',match.group(1)) if word.strip()]
        return '' if words and all(word in _TITLE_ANNOTATIONS for word in words) else match.group(0)
    result=re.sub(r'[（(]([^（）()]+)[）)]',remove_annotation,text).strip()
    while True:
        parts=re.split(r'\s*[＋+]\s*',result,maxsplit=1)
        labels=[label.strip() for label in re.split(r'[/／、,，]',parts[0])]
        if len(parts)!=2 or not parts[1].strip() or not labels or not all(label in _CONNECTION_LABELS for label in labels):break
        result=parts[1].strip()
    return result


def clean_title_reading(reading: str, grammar: str | None) -> str:
    """Strip only metadata confirmed by the title; keep manually corrected kana."""
    title = grammar or ''
    result = reading.strip()
    tail = re.search(r'[（(]([^（）()]+)[）)]\s*$', title)
    reading_tail = re.search(r'[（(]([^（）()]+)[）)]\s*$', result)
    if tail and reading_tail and grammar_pronunciation_text(tail.group(0)) == '':
        annotation = reading_tail.group(1).strip()
        legacy_annotations = {'惯用く', '慣用く', 'かんようく', 'しょめんご', 'こうご', 'せいしつ'}
        if grammar_pronunciation_text(reading_tail.group(0)) == '' or annotation in legacy_annotations:
            result = result[:reading_tail.start()].strip()
    result = grammar_pronunciation_text(result).strip()
    # Legacy readings may transliterate only half a Chinese label (e.g. めい词).
    # Recognize the label from the original title, never guess from arbitrary kana.
    parts = re.split(r'\s*[＋+]\s*', title, maxsplit=1)
    if len(parts) == 2:
        labels = [part.strip() for part in re.split(r'[/／、,，]', parts[0])]
        if labels and all(label in _CONNECTION_LABELS for label in labels):
            original_reading = re.split(r'\s*[＋+]\s*', result, maxsplit=1)
            if len(original_reading) == 2 and original_reading[1].strip():
                result = original_reading[1].strip()
    return result or reading.strip()


def enrich_card_readings(card: dict, *, _tokenizer: Any | None = None) -> tuple[dict, list[ReadingIssue]]:
    enriched = copy.deepcopy(card)
    content = enriched["content"]
    all_issues: list[ReadingIssue] = []

    supplied_reading = content.get('reading')
    title_source = clean_title_reading(supplied_reading, content.get('grammar')) if isinstance(supplied_reading, str) and supplied_reading.strip() else grammar_pronunciation_text(content.get('grammar'))
    title_result = generate_reading(
        title_source,
        expand_optional_sounds=True,
        _tokenizer=_tokenizer,
    )
    content["reading"] = title_result.value
    all_issues.extend(
        _issue(issue.code, f"语法标题：{issue.message}") for issue in title_result.issues
    )

    for index, usage in enumerate(content.get("usages", [])):
        example = usage.setdefault("example", {"ja": None, "zh": None})
        result = generate_reading(example.get("ja"), _tokenizer=_tokenizer)
        example["reading"] = result.value
        all_issues.extend(
            _issue(issue.code, f"用法 {index + 1} 日文例句：{issue.message}") for issue in result.issues
        )
    return enriched, all_issues


def example_reading_advisory(message: object) -> bool:
    """Recognize generated example-pronunciation warnings, never title/OCR issues."""
    return bool(re.match(r'^reading:(?:ambiguous_reading|oov_kanji|residual_kanji|structure_mismatch|empty_reading|classical_expression|unexpected_script):\s*用法\s+\d+\s+日文例句[：:]', str(message)))
