import copy

from omedetou_exercises.morphology import analyze_sentence
from omedetou_exercises.validation import ExerciseSource, finalize_candidate, utf16_offset, utf16_slice


def source(sentence="3時間待ったかいがあって、景色を見られた。", highlights=None):
    return ExerciseSource(
        card_id="card_0123456789ab", source_usage_key="usage_0123456789abcdef", usage_index=0,
        card_version=3, grammar="～甲斐がある", connection="动词た形＋甲斐がある", sentence=sentence,
        sentence_reading="さんじかんまったかいがあって、けしきをみられた。",
        sentence_translation_zh="等待三个小时没有白费，看到了景色。",
        grammar_meaning_zh="表示付出得到了回报。",
        highlights=highlights or [{"kind": "grammar", "group": 0, "start": 6, "end": 12, "surface": "かいがあって"}],
        fingerprints={"grammar_fingerprint": "sha256_" + "a"*64, "connection_fingerprint": "sha256_" + "b"*64, "example_fingerprint": "sha256_" + "c"*64, "highlights_fingerprint": "sha256_" + "d"*64},
    )


def candidate(answer="待った", options=None):
    return {
        "schema_version": "1.0", "suitability": "suitable", "target_highlight_group": 0,
        "answer_surface": answer, "options": options or [answer, "待つ", "待ち", "待って"],
        "analysis": {"dictionary_form": "待つ", "part_of_speech": "verb", "connection_form": "past_plain"},
        "question_reading": "さんじかんまったかいがあって、けしきをみられた。",
        "question_translation_zh": "等待三个小时没有白费，看到了景色。",
        "grammar_meaning_zh": "表示付出得到了回报。",
        "explanation": "动词た形接续。", "needs_review": False, "issues": [],
    }


def test_unique_answer_before_group_builds_reconstructable_utf16_question():
    item = source()
    result = finalize_candidate(item, candidate(), analyze_sentence(item.sentence))
    assert result.valid
    question = result.document["question"]
    assert utf16_slice(item.sentence, question["answer_start"], question["answer_end"]) == "待った"
    assert question["sentence_before"] + question["answer_surface"] + question["sentence_after"] == item.sentence
    assert question["reading"] == "さんじかんまったかいがあって、けしきをみられた。"
    assert question["translation_zh"] == "等待三个小时没有白费，看到了景色。"
    assert question["grammar_highlights"] == item.highlights
    assert result.document["grammar_meaning_zh"] == "表示付出得到了回报。"


def test_repeated_answer_before_group_is_ambiguous():
    item = source("待った人が待ったかいがあって成功した。", [{"kind":"grammar","group":0,"start":8,"end":14,"surface":"かいがあって"}])
    result = finalize_candidate(item, candidate(), analyze_sentence(item.sentence))
    assert not result.valid
    assert "answer_ambiguous" in {issue.code for issue in result.issues}


def test_answer_after_group_or_overlapping_highlight_is_rejected():
    after = source("かいがあって待った。", [{"kind":"grammar","group":0,"start":0,"end":6,"surface":"かいがあって"}])
    assert not finalize_candidate(after, candidate(), analyze_sentence(after.sentence)).valid
    overlap = source("待った。", [{"kind":"grammar","group":0,"start":0,"end":3,"surface":"待った"}])
    assert not finalize_candidate(overlap, candidate(), analyze_sentence(overlap.sentence)).valid


def test_utf16_helpers_preserve_emoji_and_extension_kanji_boundaries():
    text = "😀𠀋待った"
    assert utf16_offset(text, 2) == 4
    assert utf16_slice(text, 4, 7) == "待った"
    assert utf16_slice(text, 1, 2) is None


def test_duplicate_or_missing_correct_options_are_rejected():
    item = source()
    duplicate = candidate(options=["待った", " 待った ", "待ち", "待って"])
    assert "option_duplicate" in {issue.code for issue in finalize_candidate(item, duplicate, analyze_sentence(item.sentence)).issues}
    missing = candidate(options=["待つ", "待て", "待ち", "待って"])
    assert "correct_option_missing" in {issue.code for issue in finalize_candidate(item, missing, analyze_sentence(item.sentence)).issues}


def test_multiple_highlight_groups_require_the_declared_existing_group():
    item = source(highlights=[
        {"kind":"grammar","group":0,"start":6,"end":12,"surface":"かいがあって"},
        {"kind":"grammar","group":1,"start":16,"end":19,"surface":"られた"},
    ])
    bad = candidate(); bad["target_highlight_group"] = 3
    assert "target_group_missing" in {issue.code for issue in finalize_candidate(item, bad, analyze_sentence(item.sentence)).issues}


def test_operand_inside_full_instance_highlight_can_be_blanked_without_changing_source():
    import dataclasses
    original=[{'kind':'grammar','group':0,'start':0,'end':5,'surface':'人によって'}]
    current=dataclasses.replace(source('人によって、価値観は違う。',original),grammar='名词+によって',connection='名词＋によって')
    result=finalize_candidate(current,candidate('人',['人','人に','人で','人の']),analyze_sentence(current.sentence))
    assert result.valid
    question=result.document['question']
    assert question['sentence_before']=='' and question['sentence_after']=='によって、価値観は違う。'
    assert question['grammar_highlights']==[{'kind':'grammar','group':0,'start':1,'end':5,'surface':'によって'}]
    assert original[0]['surface']=='人によって'


def test_embedded_answer_cannot_remove_part_of_the_grammar_itself():
    import dataclasses
    text='ことになる。'
    current=dataclasses.replace(source(text,[{'kind':'grammar','group':0,'start':0,'end':5,'surface':'ことになる'}]),grammar='动词+ことになる')
    assert not finalize_candidate(current,candidate('こと',['こと','もの','ところ','わけ']),analyze_sentence(text)).valid
