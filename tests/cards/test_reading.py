from __future__ import annotations

import copy
import warnings

from omedetou_cards import reading
from omedetou_cards.reading import enrich_card_readings, generate_reading


class FakeMorpheme:
    def __init__(self, surface: str, reading: str, *, oov: bool = False):
        self._surface = surface
        self._reading = reading
        self._oov = oov

    def surface(self) -> str:
        return self._surface

    def reading_form(self) -> str:
        return self._reading

    def is_oov(self) -> bool:
        return self._oov


class FakeTokenizer:
    def __init__(self, mapping: dict[str, list[FakeMorpheme]]):
        self.mapping = mapping
        self.calls: list[str] = []

    def tokenize(self, text: str):
        self.calls.append(text)
        return self.mapping[text]


def test_kanji_readings_become_hiragana_while_structure_and_katakana_remain():
    tokenizer = FakeTokenizer({
        "～甲斐があって": [FakeMorpheme("～", "～"), FakeMorpheme("甲斐", "カイ"), FakeMorpheme("があって", "ガアッテ")],
        "名詞＋にかかわらず": [FakeMorpheme("名詞", "メイシ"), FakeMorpheme("＋", "＋"), FakeMorpheme("にかかわらず", "ニカカワラズ")],
        "カタログ＋甲斐がある": [FakeMorpheme("カタログ", "カタログ"), FakeMorpheme("＋", "＋"), FakeMorpheme("甲斐", "カイ"), FakeMorpheme("がある", "ガアル")],
    })

    assert generate_reading("～甲斐があって", _tokenizer=tokenizer).value == "～かいがあって"
    assert generate_reading("名詞＋にかかわらず", _tokenizer=tokenizer).value == "めいし＋にかかわらず"
    assert generate_reading("カタログ＋甲斐がある", _tokenizer=tokenizer).value == "カタログ＋かいがある"


def test_kana_only_text_bypasses_tokenizer_and_title_optional_sounds_expand():
    tokenizer = FakeTokenizer({})

    plain = generate_reading("これはペンです。", _tokenizer=tokenizer)
    title = generate_reading("～（よ）うが／～（よ）うと", expand_optional_sounds=True, _tokenizer=tokenizer)

    assert plain.value == "これはペンです。"
    assert title.value == "～ようが／～ようと"
    assert tokenizer.calls == []


def test_multiple_forms_keep_order_and_corresponding_separators():
    tokenizer = FakeTokenizer({
        "～甲斐があって／甲斐がある／甲斐もなく": [
            FakeMorpheme("～", "～"), FakeMorpheme("甲斐", "カイ"), FakeMorpheme("があって", "ガアッテ"),
            FakeMorpheme("／", "／"), FakeMorpheme("甲斐", "カイ"), FakeMorpheme("がある", "ガアル"),
            FakeMorpheme("／", "／"), FakeMorpheme("甲斐", "カイ"), FakeMorpheme("もなく", "モナク"),
        ]
    })

    result = generate_reading("～甲斐があって／甲斐がある／甲斐もなく", _tokenizer=tokenizer)

    assert result.value == "～かいがあって／かいがある／かいもなく"
    assert result.issues == ()


def test_uncertain_tokens_ocr_and_classical_forms_create_review_issues():
    oov = FakeTokenizer({"龘": [FakeMorpheme("龘", "龘", oov=True)]})

    oov_result = generate_reading("龘", _tokenizer=oov)
    ambiguous = generate_reading("生", _tokenizer=FakeTokenizer({"生": [FakeMorpheme("生", "セイ")]}))
    classical = generate_reading("言わずもがな", _tokenizer=FakeTokenizer({"言わずもがな": [FakeMorpheme("言わ", "イワ"), FakeMorpheme("ずもがな", "ズモガナ")]}))
    ocr = generate_reading("～かい�がある")

    assert {issue.code for issue in oov_result.issues} >= {"oov_kanji", "residual_kanji"}
    assert "ambiguous_reading" in {issue.code for issue in ambiguous.issues}
    assert "classical_expression" in {issue.code for issue in classical.issues}
    assert "suspicious_ocr" in {issue.code for issue in ocr.issues}


def test_extension_kanji_and_unexpected_latin_text_require_review():
    tokenizer = FakeTokenizer({"𠮷": [FakeMorpheme("𠮷", "𠮷", oov=True)]})

    extension_kanji = generate_reading("𠮷", _tokenizer=tokenizer)
    latin_only = generate_reading("abc")
    mixed_latin = generate_reading("これはabcです。")

    assert tokenizer.calls == ["𠮷"]
    assert {issue.code for issue in extension_kanji.issues} >= {"oov_kanji", "residual_kanji"}
    assert "unexpected_script" in {issue.code for issue in latin_only.issues}
    assert "unexpected_script" in {issue.code for issue in mixed_latin.issues}


def test_mixed_katakana_and_kanji_token_is_not_silently_rewritten():
    tokenizer = FakeTokenizer({"カタログ甲斐": [FakeMorpheme("カタログ甲斐", "カタログカイ")]})

    result = generate_reading("カタログ甲斐", _tokenizer=tokenizer)

    assert result.value == "カタログ甲斐"
    assert {issue.code for issue in result.issues} >= {"mixed_script_alignment", "residual_kanji"}


def test_enrichment_routes_title_and_each_example_independently():
    card = {
        "content": {
            "grammar": "～にしても",
            "variants": [],
            "usages": [
                {"example": {"ja": "これは本です。", "zh": "这是书。"}},
                {"example": {"ja": "これはペンです。", "zh": "这是钢笔。"}},
                {"example": {"ja": None, "zh": None}},
            ],
        }
    }
    tokenizer = FakeTokenizer({"これは本です。": [FakeMorpheme("これは", "コレハ"), FakeMorpheme("本", "ホン"), FakeMorpheme("です。", "デス。")]})

    enriched, issues = enrich_card_readings(copy.deepcopy(card), _tokenizer=tokenizer)

    assert enriched["content"]["reading"] == "～にしても"
    assert enriched["content"]["usages"][0]["example"]["reading"] == "これはほんです。"
    assert enriched["content"]["usages"][1]["example"]["reading"] == "これはペンです。"
    assert enriched["content"]["usages"][2]["example"]["reading"] is None
    assert tokenizer.calls == ["これは本です。"]
    assert issues == []


def test_real_tokenizer_uses_supported_api_without_deprecation_warning():
    reading._get_tokenizer.cache_clear()

    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        result = generate_reading("本")

    assert result.value == "ほん"


def test_title_reading_excludes_connection_labels_and_descriptive_annotations():
    for grammar,expected in [('名词+によって','によって'),('语法简体句+のではない（惯用句）','のではない'),('名詞＋によって','によって'),('～（よ）うではないか','～ようではないか')]:
        card={'content':{'grammar':grammar,'usages':[]}}
        enriched,issues=enrich_card_readings(card)
        assert enriched['content']['reading']==expected
        assert enriched['content']['grammar']==grammar
        assert not issues


def test_legacy_title_reading_cleanup_preserves_core_override_and_optional_sounds():
    from omedetou_cards.reading import clean_title_reading
    assert clean_title_reading('めい词+になくてはならないものである（惯用く）', '名词+になくてはならないものである（惯用句）') == 'になくてはならないものである'
    assert clean_title_reading('によって', '名词+によって') == 'によって'
    assert clean_title_reading('～（よ）うではないか', '～（よ）うではないか') == '～（よ）うではないか'
    assert clean_title_reading('かくにんしたよみ', '名词+日本語（惯用句）') == 'かくにんしたよみ'
    assert clean_title_reading('～（よ）う（惯用句）', '～（よ）う（惯用句）') == '～（よ）う'
    assert clean_title_reading('～（よ）', '～（よ）（惯用句）') == '～（よ）'


def test_workflow_supplied_reading_is_preserved_in_final_card():
    card = {'content': {'grammar': '生', 'reading': 'せい', 'usages': []}}
    enriched, issues = enrich_card_readings(card)
    assert enriched['content']['reading'] == 'せい'
    assert not issues
