import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from omedetou_cards.api import app


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "ordinary-pdf-envelope.json"


class LoggingTests(unittest.TestCase):
    def test_prepare_logs_metadata_not_textbook_content(self):
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
        payload["blocks"][0]["text"] += " UNIQUE_TEXTBOOK_SENTENCE"

        with self.assertLogs("omedetou.workflow", level="INFO") as captured:
            response = TestClient(app).post(
                "/v1/workflow/prepare",
                files={"intermediate_file": ("lesson.json", json.dumps(payload).encode(), "application/json")},
            )

        self.assertEqual(response.status_code, 200)
        output = "\n".join(captured.output)
        self.assertIn("chunk_count", output)
        self.assertNotIn("UNIQUE_TEXTBOOK_SENTENCE", output)


if __name__ == "__main__":
    unittest.main()
