import unittest

from omedetou_cards.ids import build_card_id


class CardIdTests(unittest.TestCase):
    def test_variant_order_and_unicode_form_do_not_change_id(self):
        source = {"document_type": "ordinary_pdf", "document_title": "第三册12课", "page": None}
        first = build_card_id(source, " ～にしても ", ["～としても", "～にしても"])
        second = build_card_id(source, "～にしても", ["～にしても", "～としても", "～としても"])
        self.assertEqual(first, second)
        self.assertRegex(first, r"^card_[0-9a-f]{12}$")

    def test_different_sources_have_different_ids(self):
        a = build_card_id({"document_title": "A", "page": 1}, "～にしても", [])
        b = build_card_id({"document_title": "B", "page": 1}, "～にしても", [])
        self.assertNotEqual(a, b)
