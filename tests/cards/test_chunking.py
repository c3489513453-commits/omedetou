import json
import unittest
from pathlib import Path

from omedetou_cards.chunking import prepare_chunks


FIXTURE = Path(__file__).parent / "fixtures" / "ordinary-pdf-envelope.json"


class ChunkingTests(unittest.TestCase):
    def test_prepare_chunks_keeps_grammar_heading_with_body(self):
        envelope = json.loads(FIXTURE.read_text(encoding="utf-8"))

        document, chunks = prepare_chunks(envelope, max_chars=200)

        self.assertEqual(document, envelope["document"])
        self.assertEqual([chunk.chunk_id for chunk in chunks], ["chunk_0001", "chunk_0002"])
        self.assertIn("～わけではない", chunks[0].text)
        self.assertIn("并不是", chunks[0].text)

    def test_prepare_chunks_preserves_source_and_order(self):
        envelope = json.loads(FIXTURE.read_text(encoding="utf-8"))

        _, chunks = prepare_chunks(envelope, max_chars=200)

        self.assertEqual([chunk.index for chunk in chunks], [1, 2])
        self.assertEqual(chunks[0].source["document_title"], "第三册12课重点语法")
        self.assertEqual(chunks[0].source["document_type"], "ordinary_pdf")
        self.assertEqual(chunks[0].source["extraction_method"], "mineru_text")
        self.assertEqual(chunks[0].source["path"], ["～わけではない"])

    def test_prepare_chunks_rejects_empty_blocks(self):
        envelope = json.loads(FIXTURE.read_text(encoding="utf-8"))
        envelope["blocks"] = []

        with self.assertRaisesRegex(ValueError, "blocks"):
            prepare_chunks(envelope, max_chars=200)

    def test_overlong_block_repeats_heading_and_source_context(self):
        envelope = json.loads(FIXTURE.read_text(encoding="utf-8"))
        body = "第一句说明。第二句说明。第三句说明。第四句说明。第五句说明。"
        envelope["blocks"] = [{"kind": "markdown_section", "text": f"# ～わけではない\n{body}", "path": ["～わけではない"]}]

        _, chunks = prepare_chunks(envelope, max_chars=35)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all("～わけではない" in chunk.text for chunk in chunks))
        self.assertTrue(all(len(chunk.text) <= 45 for chunk in chunks))
        self.assertTrue(all(chunk.source == chunks[0].source for chunk in chunks))
        reconstructed = "".join(chunk.text.split("\n", 1)[1] for chunk in chunks)
        self.assertEqual(reconstructed, body)


if __name__ == "__main__":
    unittest.main()
