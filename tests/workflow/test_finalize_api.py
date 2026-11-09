import copy
import unittest

from fastapi.testclient import TestClient

from omedetou_cards.api import app
from tests.cards.test_candidate import valid_candidate


class FinalizeApiTests(unittest.TestCase):
    def test_finalize_rechecks_candidates_and_returns_document(self):
        payload = {"document": {"title": "第三册12课重点语法", "type": "ordinary_pdf"}, "candidates": [valid_candidate()]}
        response = TestClient(app).post("/v1/workflow/finalize", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["document"]["schema_version"], "1.2")
        self.assertIn("reading", response.json()["document"]["cards"][0]["content"])

        invalid = copy.deepcopy(payload)
        invalid["candidates"][0]["cards"][0]["id"] = "forbidden"
        response = TestClient(app).post("/v1/workflow/finalize", json=invalid)
        self.assertEqual(response.status_code, 422)
        self.assertIn("cards[0]", response.text)


if __name__ == "__main__":
    unittest.main()
