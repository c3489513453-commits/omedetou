import unittest
from pathlib import Path


class PromptContractTests(unittest.TestCase):
    def test_prompt_contains_the_complete_extraction_contract(self):
        prompt = (Path(__file__).parents[2] / "prompts" / "grammar-card-extraction-v1.md").read_text(encoding="utf-8")
        for token in (
            "schema_version", "generated_at", "document", "cards", "id", "content", "grammar",
            "variants", "usages", "meaning", "connection", "collocations", "example", "ja", "zh",
            "notes", "source", "display", "document_title", "document_type", "level", "volume",
            "lesson", "page", "review", "status", "issues", "extraction_method",
            "ordinary_pdf", "scanned_pdf", "xmind", "ready", "needs_review",
            "mineru_text", "mineru_ocr", "xmind_direct", "N1", "N2", "N3", "N4", "N5",
        ):
            self.assertIn(token, prompt)
        for rule in ("一个语法点只生成一张卡片", "第一组完整例句", "不得编造", "忽略表格", "书本实际印刷页码", "只输出 JSON"):
            self.assertIn(rule, prompt)
