import unittest

from omedetou_cards.source import build_source


class SourceTests(unittest.TestCase):
    def test_ordinary_display(self):
        source = build_source("ordinary_pdf", "第三册12课重点语法", level=None, volume="第三册", lesson="第12课", page=None)
        self.assertEqual(source["display"], "第三册12课重点语法")

    def test_xmind_display(self):
        source = build_source("xmind", "综合1知识点", level=None, volume="综合1", lesson="第三课", page=None)
        self.assertEqual(source["display"], "综合1 第三课")

    def test_scanned_display_and_validation(self):
        source = build_source("scanned_pdf", "N1-N5文法详解", level="N1", volume=None, lesson=None, page=6)
        self.assertEqual(source["display"], "N1语法第6页")
        for level in (None, "N0", "N6"):
            with self.assertRaises(ValueError):
                build_source("scanned_pdf", "book", level=level, volume=None, lesson=None, page=6)
        with self.assertRaises(ValueError):
            build_source("scanned_pdf", "book", level="N1", volume=None, lesson=None, page=None)

    def test_unknown_document_type_is_rejected(self):
        with self.assertRaises(ValueError):
            build_source("image", "x", level=None, volume=None, lesson=None, page=None)
