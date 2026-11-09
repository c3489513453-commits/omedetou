from omedetou_exercises.morphology import CandidateAnalysis, analyze_sentence, compare_analysis
from omedetou_exercises.types import CodepointRange


def test_analyze_sentence_exposes_sudachi_evidence_and_spans():
    tokens = analyze_sentence("3時間待った。")
    waited = next(token for token in tokens if token.surface == "待っ")
    assert waited.dictionary_form == "待つ"
    assert waited.normalized_form == "待つ"
    assert waited.part_of_speech[0] == "動詞"
    assert waited.inflection_type
    assert waited.inflection_form
    assert waited.reading == "マッ"
    assert waited.is_oov is False
    assert "3時間待った。"[waited.start:waited.end] == waited.surface


def test_unknown_token_is_preserved_as_evidence():
    tokens = analyze_sentence("超新語XYZを使う。")
    assert "".join(token.surface for token in tokens) == "超新語XYZを使う。"
    assert any(token.is_oov for token in tokens)


def test_compare_analysis_reports_clear_contradictions_only():
    evidence = analyze_sentence("3時間待った。")
    answer = CodepointRange(3, 6)
    assert compare_analysis(CandidateAnalysis("待つ", "verb", "past_plain"), evidence, answer) == ()
    issues = compare_analysis(CandidateAnalysis("食べる", "noun", "dictionary"), evidence, answer)
    assert {issue.code for issue in issues} >= {"morphology_lemma_mismatch", "morphology_pos_mismatch", "morphology_form_mismatch"}


def test_partial_candidate_analysis_does_not_invent_a_conflict():
    evidence = analyze_sentence("3時間待った。")
    assert compare_analysis(CandidateAnalysis(None, None, None), evidence, CodepointRange(3, 6)) == ()
