import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from omedetou_cards.xmind import list_xmind_lessons, prepare_xmind


class XMindTests(unittest.TestCase):
    def make_xmind(self, root: Path) -> Path:
        content = [{"rootTopic": {"title": "综合1", "children": {"attached": [
            {"title": "第三课", "children": {"attached": [
                {"title": "～しか～ない", "children": {"attached": [{"title": "只有……"}]}},
                {"title": "动词变形表", "children": {"attached": [{"title": "五段动词"}]}},
                {"title": "～も", "children": {"attached": [{"title": "王さんも学生です"}]}}
            ]}}
        ]}}}]
        path = root / "综合1知识点.xmind"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("content.json", json.dumps(content, ensure_ascii=False))
        return path

    def test_preserves_ordered_paths_and_ignores_conjugation_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            envelope = prepare_xmind(self.make_xmind(Path(tmp))).to_dict()
        texts = [block["text"] for block in envelope["blocks"]]
        self.assertIn("～しか～ない", texts)
        self.assertIn("～も", texts)
        self.assertNotIn("动词变形表", texts)
        grammar = next(block for block in envelope["blocks"] if block["text"] == "～しか～ない")
        self.assertEqual(grammar["path"], ["综合1", "第三课", "～しか～ない"])
        self.assertEqual(envelope["extraction_method"], "xmind_tree")
        self.assertTrue(all("source_context" in block for block in envelope["blocks"]))

    def test_missing_content_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.xmind"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("metadata.json", "{}")
            with self.assertRaises(ValueError):
                prepare_xmind(path)

    def test_lists_lessons_and_can_prepare_one_lesson_subtree(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "多课.xmind"
            content = [{"rootTopic": {"title": "综合2", "children": {"attached": [
                {"title": "第三课", "children": {"attached": [{"title": "～しか～ない"}]}},
                {"title": "第四课", "children": {"attached": [{"title": "～に違いない"}, {"title": "说明"}]}},
            ]}}}]
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("content.json", json.dumps(content, ensure_ascii=False))

            self.assertEqual(list_xmind_lessons(path), [
                {"title": "第三课", "path": ["综合2", "第三课"], "topic_count": 1},
                {"title": "第四课", "path": ["综合2", "第四课"], "topic_count": 2},
            ])
            envelope = prepare_xmind(path, lesson_path=["综合2", "第四课"]).to_dict()
            self.assertEqual([block["text"] for block in envelope["blocks"]], ["第四课", "～に違いない", "说明"])
            self.assertTrue(all(block["path"][:2] == ["综合2", "第四课"] for block in envelope["blocks"]))
