from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class HighlightIssue:
    code: str
    message: str


@dataclass(frozen=True)
class HighlightResolution:
    highlights: tuple[dict[str, Any], ...]
    issues: tuple[HighlightIssue, ...]


def _issue(code: str, message: str) -> HighlightIssue:
    return HighlightIssue(code, message)


def _utf16_offset(text: str, codepoint_index: int) -> int:
    return len(text[:codepoint_index].encode("utf-16-le")) // 2


def _utf16_slice(text: str, start: int, end: int) -> str | None:
    boundaries = {_utf16_offset(text, index): index for index in range(len(text) + 1)}
    if start not in boundaries or end not in boundaries:
        return None
    return text[boundaries[start] : boundaries[end]]


def _occurrences(text: str, surface: str) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    cursor = 0
    while True:
        start = text.find(surface, cursor)
        if start < 0:
            return found
        found.append((start, start + len(surface)))
        cursor = start + 1


def _line_number(text: str, index: int) -> int:
    return text.count("\n", 0, index)


def _match_placements(text: str, surfaces: list[str]) -> list[tuple[tuple[int, int, str], ...]]:
    if any("\n" in surface or "\r" in surface for surface in surfaces):
        return []
    placements: list[tuple[tuple[int, int, str], ...]] = []

    def visit(surface_index: int, selected: list[tuple[int, int, str]]) -> None:
        if surface_index == len(surfaces):
            placements.append(tuple(selected))
            return
        surface = surfaces[surface_index]
        for start, end in _occurrences(text, surface):
            if selected and start < selected[-1][1]:
                continue
            if selected and _line_number(text, start) != _line_number(text, selected[0][0]):
                continue
            selected.append((start, end, surface))
            visit(surface_index + 1, selected)
            selected.pop()

    visit(0, [])
    return placements


def resolve_grammar_matches(japanese: str | None, matches: object) -> HighlightResolution:
    if japanese is None:
        if matches == []:
            return HighlightResolution((), ())
        return HighlightResolution((), (_issue("grammar_highlight_untrusted_model_output", "没有日文例句时 grammar_matches 必须为空数组"),))
    if not isinstance(matches, list):
        return HighlightResolution((), (_issue("grammar_highlight_untrusted_model_output", "grammar_matches 必须是数组"),))
    if not matches:
        return HighlightResolution((), (_issue("grammar_highlight_matches_missing", "日文例句缺少语法匹配"),))

    all_placements: list[list[tuple[tuple[int, int, str], ...]]] = []
    for match in matches:
        if not isinstance(match, dict) or set(match) != {"surfaces"}:
            return HighlightResolution((), (_issue("grammar_highlight_untrusted_model_output", "每个 grammar match 必须只包含 surfaces"),))
        surfaces = match.get("surfaces")
        if not isinstance(surfaces, list) or not surfaces or any(not isinstance(item, str) or not item for item in surfaces):
            return HighlightResolution((), (_issue("grammar_highlight_untrusted_model_output", "surfaces 必须是非空字符串数组"),))
        if any(not _occurrences(japanese, surface) for surface in surfaces):
            return HighlightResolution((), (_issue("grammar_highlight_surface_missing", "候选 surface 不在日文例句中"),))
        placements = _match_placements(japanese, surfaces)
        if not placements:
            return HighlightResolution((), (_issue("grammar_highlight_order_invalid", "候选片段顺序错误或跨越了多条例句"),))
        all_placements.append(placements)

    solutions: list[tuple[tuple[tuple[int, int, str], ...], ...]] = []

    def combine(match_index: int, selected: list[tuple[tuple[int, int, str], ...]]) -> None:
        if len(solutions) > 1:
            return
        if match_index == len(all_placements):
            solutions.append(tuple(selected))
            return
        previous_end = selected[-1][-1][1] if selected else 0
        for placement in all_placements[match_index]:
            if selected and placement[0][0] < previous_end:
                continue
            selected.append(placement)
            combine(match_index + 1, selected)
            selected.pop()

    combine(0, [])
    if not solutions:
        return HighlightResolution((), (_issue("grammar_highlight_order_invalid", "多个 grammar match 无法按正文顺序排列"),))
    if len(solutions) != 1:
        return HighlightResolution((), (_issue("grammar_highlight_ambiguous", "语法片段存在多个合法定位方案"),))

    highlights = tuple(
        {
            "kind": "grammar",
            "group": group,
            "start": _utf16_offset(japanese, start),
            "end": _utf16_offset(japanese, end),
            "surface": surface,
        }
        for group, placement in enumerate(solutions[0])
        for start, end, surface in placement
    )
    issues = validate_highlights(japanese, highlights, require_match=True)
    return HighlightResolution((), issues) if issues else HighlightResolution(highlights, ())


def enrich_card_highlights(card: dict) -> tuple[dict, list[HighlightIssue]]:
    issues: list[HighlightIssue] = []
    for usage in card.get("content", {}).get("usages", []):
        example = usage.setdefault("example", {"ja": None, "zh": None, "grammar_matches": []})
        matches = example.pop("grammar_matches", None)
        result = resolve_grammar_matches(example.get("ja"), matches)
        example["highlights"] = list(result.highlights)
        issues.extend(result.issues)
    return card, issues


def validate_highlights(
    japanese: str | None,
    highlights: object,
    *,
    require_match: bool,
) -> tuple[HighlightIssue, ...]:
    if not isinstance(highlights, (list, tuple)):
        return (_issue("grammar_highlight_range_invalid", "highlights 必须是数组"),)
    if japanese is None:
        return () if not highlights else (_issue("grammar_highlight_range_invalid", "没有日文例句时 highlights 必须为空数组"),)
    if require_match and not highlights:
        return (_issue("grammar_highlight_matches_missing", "日文例句必须包含可信语法高亮"),)

    issues: list[HighlightIssue] = []
    previous_end = -1
    previous_group = -1
    group_line: dict[int, int] = {}
    seen_groups: set[int] = set()
    for item in highlights:
        if not isinstance(item, dict) or set(item) != {"kind", "group", "start", "end", "surface"}:
            issues.append(_issue("grammar_highlight_range_invalid", "高亮项字段不完整"))
            continue
        kind, group = item.get("kind"), item.get("group")
        start, end, surface = item.get("start"), item.get("end"), item.get("surface")
        if kind != "grammar" or isinstance(group, bool) or not isinstance(group, int) or group < 0:
            issues.append(_issue("grammar_highlight_range_invalid", "kind 或 group 非法"))
            continue
        if isinstance(start, bool) or isinstance(end, bool) or not isinstance(start, int) or not isinstance(end, int) or start < 0 or end <= start:
            issues.append(_issue("grammar_highlight_range_invalid", "高亮范围必须是非空 UTF-16 半开区间"))
            continue
        sliced = _utf16_slice(japanese, start, end)
        if sliced is None:
            issues.append(_issue("grammar_highlight_range_invalid", "高亮范围越界或切断 UTF-16 代理对"))
            continue
        if not isinstance(surface, str) or not surface or sliced != surface:
            issues.append(_issue("grammar_highlight_surface_mismatch", "surface 与例句范围不一致"))
        elif "\n" in surface or "\r" in surface:
            issues.append(_issue("grammar_highlight_order_invalid", "单个高亮片段不得跨越多条例句"))
        line = _line_number(japanese, len(japanese.encode("utf-16-le")[: start * 2].decode("utf-16-le", errors="ignore")))
        if group in group_line and group_line[group] != line:
            issues.append(_issue("grammar_highlight_order_invalid", "同一 group 不得跨越多条例句"))
        group_line.setdefault(group, line)
        if group < previous_group or group > previous_group + 1:
            issues.append(_issue("grammar_highlight_order_invalid", "group 必须从 0 连续并按顺序排列"))
        if group in seen_groups and group != previous_group:
            issues.append(_issue("grammar_highlight_order_invalid", "同一 group 的片段必须相邻排列"))
        if start < previous_end:
            issues.append(_issue("grammar_highlight_overlap", "高亮范围不得重叠或倒序"))
        seen_groups.add(group)
        previous_group = group
        previous_end = max(previous_end, end)

    unique: dict[str, HighlightIssue] = {}
    for issue in issues:
        unique.setdefault(issue.code, issue)
    return tuple(unique.values())
