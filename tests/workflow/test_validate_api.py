import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from omedetou_cards.api import app
from omedetou_cards.finalize import finalize_document
from tests.cards.test_candidate import valid_candidate


class ValidateApiTests(unittest.TestCase):
    def valid_document(self):
        return finalize_document({"title": "第三册12课重点语法", "type": "ordinary_pdf"}, [valid_candidate()], "2026-09-28T12:00:00+08:00")[0]

    def test_valid_document_is_downloadable(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"OMEDETOU_WORKFLOW_RESULT_ROOT": directory}):
            client = TestClient(app)
            response = client.post("/v1/workflow/validate", json={"document": self.valid_document()})
            self.assertTrue(response.json()["valid"])
            download = client.get(response.json()["download_url"])
            self.assertEqual(download.status_code, 200)
            self.assertEqual(download.json()["schema_version"], "1.2")
            self.assertEqual(download.headers["cache-control"], "no-store")

    def test_invalid_document_creates_no_result(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"OMEDETOU_WORKFLOW_RESULT_ROOT": directory}):
            invalid = self.valid_document()
            del invalid["cards"][0]["content"]["grammar"]
            response = TestClient(app).post("/v1/workflow/validate", json={"document": invalid})
            self.assertFalse(response.json()["valid"])
            self.assertNotIn("download_url", response.json())
            self.assertEqual(list(Path(directory).glob("*.json")), [])


if __name__ == "__main__":
    unittest.main()
