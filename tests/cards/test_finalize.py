import copy
import unittest

from omedetou_cards.finalize import finalize_document
from tests.cards.test_candidate import valid_candidate


class FinalizeTests(unittest.TestCase):
    def test_identical_candidates_merge_and_keep_stable_id(self):
        first = valid_candidate()
        second = copy.deepcopy(first)
        second["chunk_id"] = "chunk_0002"
        second["cards"][0]["content"]["variants"] = ["～というわけではない", "～というわけではない"]
        first["cards"][0]["content"]["variants"] = ["～というわけではない"]

        document, stats = finalize_document(
            {"title": "第三册12课重点语法", "type": "ordinary_pdf"},
            [second, first],
            "2026-09-28T12:00:00+08:00",
        )

        self.assertEqual(len(document["cards"]), 1)
        self.assertRegex(document["cards"][0]["id"], r"^card_[0-9a-f]{12}$")
        self.assertEqual(stats["duplicate_merged"], 1)

    def test_conflicting_meanings_become_review_item(self):
        first = valid_candidate()
        second = copy.deepcopy(first)
        second["chunk_id"] = "chunk_0002"
        second["cards"][0]["content"]["usages"][0]["meaning"] = "完全不同的含义"

        document, stats = finalize_document(
            {"title": "第三册12课重点语法", "type": "ordinary_pdf"},
            [first, second],
            "2026-09-28T12:00:00+08:00",
        )

        card = document["cards"][0]
        self.assertEqual(card["review"]["status"], "needs_review")
        self.assertTrue(any("meaning" in issue and "chunk_0001" in issue and "chunk_0002" in issue for issue in card["review"]["issues"]))
        self.assertEqual(stats["conflict_count"], 1)
        self.assertEqual(stats["review_items"][0]["id"], card["id"])


if __name__ == "__main__":
    unittest.main()
