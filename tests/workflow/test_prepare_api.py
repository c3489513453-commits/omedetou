import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from omedetou_cards.api import app


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "ordinary-pdf-envelope.json"


class PrepareApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_and_valid_prepare(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        response = self.client.post(
            "/v1/workflow/prepare",
            files={"intermediate_file": ("lesson.json", FIXTURE.read_bytes(), "application/json")},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["stats"]["chunk_count"], 2)
        self.assertEqual(data["chunks"][0]["chunk_id"], "chunk_0001")

    def test_prepare_rejects_malformed_json(self):
        response = self.client.post("/v1/workflow/prepare", files={"intermediate_file": ("bad.json", b"{MALFORMED_SECRET", "application/json")})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("MALFORMED_SECRET", response.text)

    def test_prepare_rejects_unsupported_document_before_model_stage(self):
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
        payload["document"]["type"] = "xmind"
        response = self.client.post(
            "/v1/workflow/prepare",
            files={"intermediate_file": ("x.json", json.dumps(payload).encode(), "application/json")},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["stage"], "prepare")


if __name__ == "__main__":
    unittest.main()
