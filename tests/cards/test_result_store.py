import tempfile
import unittest
from pathlib import Path

from omedetou_cards.result_store import ResultStore


class ResultStoreTests(unittest.TestCase):
    def test_save_load_and_expire(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResultStore(Path(directory), ttl_seconds=10)
            result_id = store.save({"日本語": "文法"})
            self.assertRegex(result_id, r"^[A-Za-z0-9_-]{20,}$")
            path = store.load(result_id)
            self.assertIn('"日本語": "文法"', path.read_text(encoding="utf-8"))
            self.assertEqual(store.purge_expired(now=path.stat().st_mtime + 11), 1)
            self.assertIsNone(store.load(result_id))

    def test_path_traversal_never_leaves_root(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResultStore(Path(directory), ttl_seconds=10)
            self.assertIsNone(store.load("../../secret"))


if __name__ == "__main__":
    unittest.main()
