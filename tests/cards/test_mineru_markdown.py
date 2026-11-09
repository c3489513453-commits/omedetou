import unittest
from pathlib import Path

from omedetou_cards.mineru_markdown import prepare_mineru_markdown


class MineruMarkdownTests(unittest.TestCase):
    def test_cleanup_preserves_headings_and_examples(self):
        markdown = (Path(__file__).parent / "fixtures" / "mineru-sample.md").read_text(encoding="utf-8")
        envelope = prepare_mineru_markdown(
            markdown,
            {"title": "第三册12课重点语法", "type": "ordinary_pdf"},
            "mineru_text",
        ).to_dict()
        serialized = str(envelope)
        self.assertEqual(envelope["envelope_version"], "1.1")
        self.assertIn("source_context", envelope["blocks"][0])
        self.assertIn("～ひとつ～ない", serialized)
        self.assertIn("①彼は", serialized)
        self.assertIn("②空には", serialized)
        self.assertNotIn("THIS_MUST_NOT_SURVIVE", serialized)
        self.assertNotIn("动词 | 变形", serialized)
        self.assertTrue(any("表格" in warning for warning in envelope["warnings"]))

    def test_invalid_extraction_method_is_rejected(self):
        with self.assertRaises(ValueError):
            prepare_mineru_markdown("# x", {"title": "x", "type": "ordinary_pdf"}, "unknown")
