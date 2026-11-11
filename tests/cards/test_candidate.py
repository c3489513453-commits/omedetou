import copy
import json
import unittest

from omedetou_cards.candidate import check_candidate, extract_candidate_json


def valid_candidate():
    return {
        "chunk_id": "chunk_0001",
        "cards": [{
            "content": {"grammar": "～わけではない", "variants": [], "usages": [{
                "meaning": "并不是……", "connection": None, "collocations": [],
                "example": {"ja": None, "zh": None, "grammar_matches": []}, "notes": None,
            }]},
            "source": {"display": "第三册12课重点语法", "document_title": "第三册12课重点语法", "document_type": "ordinary_pdf", "level": None, "volume": "第三册", "lesson": "第12课", "page": None},
            "review": {"status": "ready", "issues": [], "extraction_method": "mineru_text"},
        }],
    }


class CandidateTests(unittest.TestCase):
    def test_frequency_is_optional_metadata_and_not_part_of_grammar_title(self):
        data=valid_candidate()
        data['cards'][0]['content']['grammar']='～という（频次：10次）'
        cleaned=extract_candidate_json(json.dumps(data,ensure_ascii=False))
        self.assertEqual(cleaned['cards'][0]['content']['grammar'],'～という')
        self.assertEqual(cleaned['cards'][0]['source']['exam_frequency']['count'],10)
        _,errors=check_candidate(json.dumps(cleaned,ensure_ascii=False),'chunk_0001')
        self.assertEqual(errors,[])
    def test_exam_source_without_frequency_is_valid_and_optional(self):
        data=valid_candidate()
        data['cards'][0]['source']['exam_frequency']={'sources':['N5-2017.7真题']}
        checked,errors=check_candidate(json.dumps(data,ensure_ascii=False),'chunk_0001')
        self.assertEqual(errors,[])
        self.assertNotIn('count',checked['cards'][0]['source']['exam_frequency'])
        for invalid in [{'count':-1},{'sources':[17]},{'count':2,'start_year':2017}]:
            data['cards'][0]['source']['exam_frequency']=invalid
            _,errors=check_candidate(json.dumps(data,ensure_ascii=False),'chunk_0001')
            self.assertTrue(errors,invalid)

    def test_accepts_workflow_title_reading_without_requiring_it_for_legacy_candidates(self):
        data = valid_candidate()
        data['cards'][0]['content']['reading'] = 'わけではない'
        checked, errors = check_candidate(json.dumps(data, ensure_ascii=False), 'chunk_0001')
        self.assertEqual(errors, [])
        self.assertEqual(checked['cards'][0]['content']['reading'], 'わけではない')

    def test_first_example_removes_matches_belonging_to_second_sentence_even_with_same_surface(self):
        data = valid_candidate()
        example = data["cards"][0]["content"]["usages"][0]["example"]
        example.update(ja="気温に伴って変わる。\n交通量に伴って増える。", zh="随气温变化。\n随交通量增加。",
                       grammar_matches=[{"surfaces": ["に伴って"]}, {"surfaces": ["に伴って"]}])
        cleaned = extract_candidate_json(json.dumps(data, ensure_ascii=False))["cards"][0]["content"]["usages"][0]["example"]
        self.assertEqual(cleaned["grammar_matches"], [{"surfaces": ["に伴って"]}])

    def test_first_example_keeps_two_actual_occurrences_in_first_sentence(self):
        data = valid_candidate()
        example = data["cards"][0]["content"]["usages"][0]["example"]
        example.update(ja="Aに伴ってBに伴って変わる。\nCに伴って増える。", zh="第一句。\n第二句。",
                       grammar_matches=[{"surfaces": ["に伴って"]}] * 3)
        cleaned = extract_candidate_json(json.dumps(data, ensure_ascii=False))["cards"][0]["content"]["usages"][0]["example"]
        self.assertEqual(len(cleaned["grammar_matches"]), 2)

    def test_extract_removes_duplicated_extraction_method_outside_review(self):
        data = valid_candidate()
        data["cards"][0]["source"]["extraction_method"] = "mineru_text"

        candidate = extract_candidate_json(json.dumps(data, ensure_ascii=False))

        self.assertNotIn("extraction_method", candidate["cards"][0]["source"])
        self.assertEqual(candidate["cards"][0]["review"]["extraction_method"], "mineru_text")

    def test_extract_rebuilds_missing_source_display_with_shared_source_rules(self):
        data = valid_candidate()
        data["cards"][0]["source"]["display"] = None

        candidate = extract_candidate_json(json.dumps(data, ensure_ascii=False))

        self.assertEqual(candidate["cards"][0]["source"]["display"], "第三册12课重点语法")

    def test_extract_keeps_only_first_example_when_ordinary_pdf_usages_differ_only_by_examples(self):
        data = valid_candidate()
        usage = data["cards"][0]["content"]["usages"][0]
        usage["meaning"] = "表示根据判断得出的结果"
        usage["connection"] = "接在动词连体形后"
        usage["example"] = {"ja": "例文一。", "zh": "例句一。", "grammar_matches": [{"surfaces": ["例文"]}]}
        second = copy.deepcopy(usage)
        second["example"] = {"ja": "例文二。", "zh": "例句二。", "grammar_matches": [{"surfaces": ["例文"]}]}
        data["cards"][0]["content"]["usages"].append(second)

        candidate = extract_candidate_json(json.dumps(data, ensure_ascii=False))

        usages = candidate["cards"][0]["content"]["usages"]
        self.assertEqual(len(usages), 1)
        self.assertEqual(usages[0]["example"]["ja"], "例文一。")
        self.assertEqual(usages[0]["example"]["zh"], "例句一。")
        self.assertEqual(usages[0]["example"]["grammar_matches"], [{"surfaces": ["例文"]}])

    def test_extract_preserves_existing_example_merge_for_xmind_candidates(self):
        data = valid_candidate()
        data["cards"][0]["source"]["document_type"] = "xmind"
        usage = data["cards"][0]["content"]["usages"][0]
        usage["meaning"] = "表示根据判断得出的结果"
        usage["example"] = {"ja": "例文一。", "zh": "例句一。", "grammar_matches": [{"surfaces": ["例文"]}]}
        second = copy.deepcopy(usage)
        second["example"] = {"ja": "例文二。", "zh": "例句二。", "grammar_matches": [{"surfaces": ["例文"]}]}
        data["cards"][0]["content"]["usages"].append(second)

        candidate = extract_candidate_json(json.dumps(data, ensure_ascii=False))

        usages = candidate["cards"][0]["content"]["usages"]
        self.assertEqual(len(usages), 1)
        self.assertEqual(usages[0]["example"]["ja"], "例文一。\n例文二。")

    def test_extract_keeps_only_first_multiline_example_for_ordinary_pdf(self):
        data = valid_candidate()
        example = data["cards"][0]["content"]["usages"][0]["example"]
        example["ja"] = "例文一。\n例文二。"
        example["zh"] = "例句一。\n例句二。"
        example["grammar_matches"] = [
            {"surfaces": ["例文一"]},
            {"surfaces": ["例文二"]},
        ]

        candidate = extract_candidate_json(json.dumps(data, ensure_ascii=False))

        cleaned = candidate["cards"][0]["content"]["usages"][0]["example"]
        self.assertEqual(cleaned["ja"], "例文一。")
        self.assertEqual(cleaned["zh"], "例句一。")
        self.assertEqual(cleaned["grammar_matches"], [{"surfaces": ["例文一"]}])

    def test_candidate_requires_ordered_surfaces_and_forbids_model_offsets(self):
        data = valid_candidate()
        data["cards"][0]["content"]["usages"][0]["example"] = {
            "ja": "これしか方法がない。",
            "zh": "只有这个办法。",
            "grammar_matches": [{"surfaces": ["しか", "ない"]}],
        }

        candidate, errors = check_candidate(json.dumps(data, ensure_ascii=False), "chunk_0001")
        self.assertIsNotNone(candidate)
        self.assertEqual(errors, [])

        data["cards"][0]["content"]["usages"][0]["example"]["grammar_matches"][0]["start"] = 2
        candidate, errors = check_candidate(json.dumps(data, ensure_ascii=False), "chunk_0001")
        self.assertIsNone(candidate)
        self.assertTrue(any("start" in error.message for error in errors))

    def test_malformed_match_shape_is_kept_for_local_review_instead_of_rejecting_batch(self):
        data = valid_candidate()
        data["cards"][0]["content"]["usages"][0]["example"] = {
            "ja": "例文です。", "zh": None, "grammar_matches": {"surfaces": ["例文"]}
        }

        candidate, errors = check_candidate(json.dumps(data, ensure_ascii=False), "chunk_0001")

        self.assertIsNotNone(candidate)
        self.assertEqual(errors, [])

    def test_extract_repairs_unescaped_quotes_inside_json_strings(self):
        raw = json.dumps(valid_candidate(), ensure_ascii=False)
        raw = raw.replace(
            '"并不是……"',
            '"表示判断。“结果就..."、"也就是说...""',
        )

        candidate = extract_candidate_json(raw)

        meaning = candidate["cards"][0]["content"]["usages"][0]["meaning"]
        self.assertEqual(meaning, '表示判断。“结果就..."、"也就是说..."')

    def test_accepts_missing_candidate_meaning_only_for_review(self):
        data = valid_candidate()
        data["cards"][0]["content"]["usages"][0]["meaning"] = None
        data["cards"][0]["review"] = {
            "status": "needs_review",
            "issues": ["仅提取到接续，缺少含义"],
            "extraction_method": "mineru_text",
        }

        candidate, errors = check_candidate(json.dumps(data, ensure_ascii=False), "chunk_0001")

        self.assertIsNotNone(candidate)
        self.assertEqual(errors, [])

    def test_rejects_missing_candidate_meaning_without_review_issue(self):
        data = valid_candidate()
        data["cards"][0]["content"]["usages"][0]["meaning"] = None

        candidate, errors = check_candidate(json.dumps(data, ensure_ascii=False), "chunk_0001")

        self.assertIsNone(candidate)
        self.assertTrue(any(error.path == "cards[0].content.usages[0].meaning" for error in errors))

    def test_accepts_complete_candidate(self):
        candidate, errors = check_candidate(json.dumps(valid_candidate(), ensure_ascii=False), "chunk_0001")
        self.assertEqual(candidate["chunk_id"], "chunk_0001")
        self.assertEqual(errors, [])

    def test_rejects_markdown_wrapping(self):
        candidate, errors = check_candidate("```json\n{}\n```", "chunk_0001")
        self.assertIsNone(candidate)
        self.assertEqual(errors[0].path, "$")

    def test_rejects_final_id_with_precise_path(self):
        data = valid_candidate()
        data["cards"][0]["id"] = "card_123456789abc"
        _, errors = check_candidate(json.dumps(data), "chunk_0001")
        self.assertTrue(any(error.path == "cards[0]" and "id" in error.message for error in errors))

    def test_rejects_wrong_chunk_and_empty_review_issues(self):
        data = valid_candidate()
        data["chunk_id"] = "chunk_9999"
        data["cards"][0]["review"] = {"status": "needs_review", "issues": [], "extraction_method": "mineru_text"}
        _, errors = check_candidate(json.dumps(data), "chunk_0001")
        paths = {error.path for error in errors}
        self.assertIn("chunk_id", paths)
        self.assertIn("cards[0].review.issues", paths)


if __name__ == "__main__":
    unittest.main()
