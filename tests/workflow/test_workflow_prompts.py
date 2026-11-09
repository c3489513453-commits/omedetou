import unittest
from pathlib import Path


ROOT = Path(__file__).parents[2]


class WorkflowPromptTests(unittest.TestCase):
    def test_candidate_and_repair_prompts_enforce_contract(self):
        candidate = (ROOT / "prompts" / "grammar-card-candidate-v1.md").read_text(encoding="utf-8")
        repair = (ROOT / "prompts" / "grammar-card-repair-v1.md").read_text(encoding="utf-8")
        for phrase in ["纯 JSON", "不得生成 `id`", "不得编造", "chunk_id", "needs_review"]:
            self.assertIn(phrase, candidate)
        for phrase in ["grammar_matches", "surfaces", "不得输出 `start`、`end`", "同一语法在例句中实际出现多次"]:
            self.assertIn(phrase, candidate)
        for phrase in ["只修正列出的错误", "不得补充", "最多一次"]:
            self.assertIn(phrase, repair)


if __name__ == "__main__":
    unittest.main()
