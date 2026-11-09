import json
import unittest

from fastapi.testclient import TestClient

from omedetou_cards.api import app
from tests.cards.test_candidate import valid_candidate


class CandidateApiTests(unittest.TestCase):
    def test_returns_validated_candidate_or_errors(self):
        client = TestClient(app)
        good = client.post("/v1/workflow/check-candidate", json={"raw_output": json.dumps(valid_candidate()), "expected_chunk_id": "chunk_0001"})
        self.assertTrue(good.json()["valid"])
        bad = client.post("/v1/workflow/check-candidate", json={"raw_output": "not json", "expected_chunk_id": "chunk_0001"})
        self.assertFalse(bad.json()["valid"])
        self.assertNotIn("not json", bad.text)


if __name__ == "__main__":
    unittest.main()
