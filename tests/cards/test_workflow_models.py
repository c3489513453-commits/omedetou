import unittest


class WorkflowModelTests(unittest.TestCase):
    def test_error_serializes_to_machine_readable_path_and_message(self):
        from omedetou_cards.workflow_models import WorkflowError

        error = WorkflowError("cards[0].id", "不允许")

        self.assertEqual(error.to_dict(), {"path": "cards[0].id", "message": "不允许"})

    def test_chunk_serializes_all_workflow_context(self):
        from omedetou_cards.workflow_models import WorkflowChunk

        chunk = WorkflowChunk(
            chunk_id="chunk_0001",
            index=1,
            source={"display": "第三册12课重点语法"},
            text="# ～わけではない\n并不是……",
            warnings=["请复核"],
        )

        self.assertEqual(
            chunk.to_dict(),
            {
                "chunk_id": "chunk_0001",
                "index": 1,
                "source": {"display": "第三册12课重点语法"},
                "text": "# ～わけではない\n并不是……",
                "warnings": ["请复核"],
            },
        )


if __name__ == "__main__":
    unittest.main()
