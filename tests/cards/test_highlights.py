from omedetou_cards.highlights import resolve_grammar_matches, validate_highlights


def test_resolves_continuous_inflected_surface_with_utf16_offsets():
    result = resolve_grammar_matches(
        "日本語を話せるようになりました。",
        [{"surfaces": ["ようになりました"]}],
    )

    assert result.issues == ()
    assert result.highlights == (
        {"kind": "grammar", "group": 0, "start": 7, "end": 15, "surface": "ようになりました"},
    )


def test_resolves_split_and_repeated_matches_into_distinct_groups():
    result = resolve_grammar_matches(
        "これしか方法がないし、今しか時間がない。",
        [
            {"surfaces": ["しか", "ない"]},
            {"surfaces": ["しか", "ない"]},
        ],
    )

    assert result.issues == ()
    assert result.highlights == (
        {"kind": "grammar", "group": 0, "start": 2, "end": 4, "surface": "しか"},
        {"kind": "grammar", "group": 0, "start": 7, "end": 9, "surface": "ない"},
        {"kind": "grammar", "group": 1, "start": 12, "end": 14, "surface": "しか"},
        {"kind": "grammar", "group": 1, "start": 17, "end": 19, "surface": "ない"},
    )


def test_rejects_ambiguous_single_match_when_surface_occurs_twice():
    result = resolve_grammar_matches("これしかなく、今しかない。", [{"surfaces": ["しか"]}])

    assert result.highlights == ()
    assert [issue.code for issue in result.issues] == ["grammar_highlight_ambiguous"]


def test_rejects_missing_surface_and_wrong_surface_order():
    missing = resolve_grammar_matches("方法がない。", [{"surfaces": ["しか", "ない"]}])
    wrong_order = resolve_grammar_matches("これしか方法がない。", [{"surfaces": ["ない", "しか"]}])

    assert [issue.code for issue in missing.issues] == ["grammar_highlight_surface_missing"]
    assert [issue.code for issue in wrong_order.issues] == ["grammar_highlight_order_invalid"]


def test_split_match_cannot_join_two_newline_separated_examples():
    result = resolve_grammar_matches("これしか。\n方法はない。", [{"surfaces": ["しか", "ない"]}])

    assert result.highlights == ()
    assert [issue.code for issue in result.issues] == ["grammar_highlight_order_invalid"]


def test_utf16_offsets_count_supplementary_cjk_and_emoji_as_two_units():
    rare = resolve_grammar_matches("𠮷野家でしか食べない。", [{"surfaces": ["しか", "ない"]}])
    emoji = resolve_grammar_matches("😀ようになりました。", [{"surfaces": ["ようになりました"]}])

    assert rare.highlights == (
        {"kind": "grammar", "group": 0, "start": 5, "end": 7, "surface": "しか"},
        {"kind": "grammar", "group": 0, "start": 9, "end": 11, "surface": "ない"},
    )
    assert emoji.highlights == (
        {"kind": "grammar", "group": 0, "start": 2, "end": 10, "surface": "ようになりました"},
    )


def test_validate_rejects_overlap_surface_mismatch_and_broken_surrogate_boundary():
    japanese = "😀しかない。"

    overlap = validate_highlights(
        japanese,
        [
            {"kind": "grammar", "group": 0, "start": 2, "end": 4, "surface": "しか"},
            {"kind": "grammar", "group": 0, "start": 3, "end": 6, "surface": "かない"},
        ],
        require_match=True,
    )
    mismatch = validate_highlights(
        japanese,
        [{"kind": "grammar", "group": 0, "start": 2, "end": 4, "surface": "ない"}],
        require_match=True,
    )
    broken = validate_highlights(
        japanese,
        [{"kind": "grammar", "group": 0, "start": 1, "end": 4, "surface": "😀し"}],
        require_match=True,
    )

    assert "grammar_highlight_overlap" in {issue.code for issue in overlap}
    assert [issue.code for issue in mismatch] == ["grammar_highlight_surface_mismatch"]
    assert [issue.code for issue in broken] == ["grammar_highlight_range_invalid"]


def test_null_example_requires_empty_matches_and_empty_highlights():
    resolved = resolve_grammar_matches(None, [])
    invalid = validate_highlights(None, [{"kind": "grammar", "group": 0, "start": 0, "end": 1, "surface": "x"}], require_match=False)

    assert resolved.highlights == ()
    assert resolved.issues == ()
    assert [issue.code for issue in invalid] == ["grammar_highlight_range_invalid"]


def test_formal_validation_rejects_groups_and_surfaces_crossing_lf_or_crlf():
    for japanese, second_start, second_end in (("これしか。\n方法はない。", 9, 11), ("これしか。\r\n方法はない。", 10, 12)):
        highlights = [
            {"kind": "grammar", "group": 0, "start": 2, "end": 4, "surface": "しか"},
            {"kind": "grammar", "group": 0, "start": second_start, "end": second_end, "surface": "ない"},
        ]
        issues = validate_highlights(japanese, highlights, require_match=True)
        assert "grammar_highlight_order_invalid" in {issue.code for issue in issues}

    result = resolve_grammar_matches("これしか。\n方法はない。", [{"surfaces": ["しか。\n方法はない"]}])
    assert result.highlights == ()
    assert [issue.code for issue in result.issues] == ["grammar_highlight_order_invalid"]
