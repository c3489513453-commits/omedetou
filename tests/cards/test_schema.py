import copy
import json
import unittest
from pathlib import Path

from jsonschema import ValidationError

from omedetou_cards.schema import load_schema, validate_document


FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class GrammarCardSchemaTests(unittest.TestCase):
    def test_valid_multi_usage_document(self):
        validate_document(load_fixture("valid-multi-usage.json"))

    def test_valid_reading_document_uses_complete_v1_1_contract(self):
        data = load_fixture("valid-reading-v1.1.json")

        validate_document(data)

        self.assertEqual(load_schema("1.1")["title"], "Omedetou Japanese Grammar Cards 1.1")

    def test_v1_1_requires_title_reading_but_allows_empty_example_reading(self):
        missing_title = load_fixture("valid-reading-v1.1.json")
        del missing_title["cards"][0]["content"]["reading"]
        empty_example = load_fixture("valid-reading-v1.1.json")
        empty_example["cards"][0]["content"]["usages"][0]["example"]["reading"] = ""

        with self.assertRaises(ValidationError):
            validate_document(missing_title)
        validate_document(empty_example)

    def test_v1_1_keeps_null_japanese_example_and_reading_paired(self):
        reading_without_example = load_fixture("valid-reading-v1.1.json")
        reading_without_example["cards"][0]["content"]["usages"][1]["example"]["reading"] = "れいぶん"
        missing_reading_for_example = load_fixture("valid-reading-v1.1.json")
        missing_reading_for_example["cards"][0]["content"]["usages"][0]["example"]["reading"] = None

        with self.assertRaises(ValidationError):
            validate_document(reading_without_example)
        validate_document(missing_reading_for_example)

    def test_valid_highlight_document_uses_complete_v1_2_contract(self):
        data = load_fixture("valid-highlights-v1.2.json")

        validate_document(data)

        self.assertEqual(load_schema("1.2")["title"], "Omedetou Japanese Grammar Cards 1.2")

    def test_v1_2_requires_highlights_and_null_example_requires_empty_array(self):
        missing = load_fixture("valid-highlights-v1.2.json")
        del missing["cards"][0]["content"]["usages"][0]["example"]["highlights"]
        null_with_highlight = load_fixture("valid-highlights-v1.2.json")
        null_with_highlight["cards"][0]["content"]["usages"][1]["example"]["highlights"] = [
            {"kind": "grammar", "group": 0, "start": 0, "end": 1, "surface": "x"}
        ]

        with self.assertRaises(ValidationError):
            validate_document(missing)
        with self.assertRaises(ValidationError):
            validate_document(null_with_highlight)

    def test_v1_2_rejects_invalid_highlight_structure(self):
        for field, value in (("kind", "meaning"), ("group", -1), ("start", -1), ("end", 0), ("surface", "")):
            data = load_fixture("valid-highlights-v1.2.json")
            data["cards"][0]["content"]["usages"][0]["example"]["highlights"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                validate_document(data)

    def test_explicit_version_must_match_document_version(self):
        with self.assertRaises(ValidationError):
            validate_document(load_fixture("valid-multi-usage.json"), expected_version="1.1")

    def test_missing_fixed_optional_field_is_invalid(self):
        data = load_fixture("valid-multi-usage.json")
        del data["cards"][0]["content"]["usages"][0]["connection"]
        with self.assertRaises(ValidationError):
            validate_document(data)

    def test_invalid_scanned_levels_are_rejected(self):
        data = load_fixture("invalid-scanned-level.json")
        with self.assertRaises(ValidationError):
            validate_document(data)
        data["cards"][0]["source"]["level"] = "N6"
        with self.assertRaises(ValidationError):
            validate_document(data)

    def test_scanned_page_cannot_be_null(self):
        with self.assertRaises(ValidationError):
            validate_document(load_fixture("invalid-scanned-page.json"))

    def test_collocations_must_be_an_array(self):
        data = load_fixture("valid-multi-usage.json")
        data["cards"][0]["content"]["usages"][0]["collocations"] = "惯用搭配"
        with self.assertRaises(ValidationError):
            validate_document(data)

    def test_needs_review_requires_an_issue(self):
        data = copy.deepcopy(load_fixture("valid-multi-usage.json"))
        data["cards"][0]["review"] = {"status": "needs_review", "issues": [], "extraction_method": "mineru_text"}
        with self.assertRaises(ValidationError):
            validate_document(data)

    def test_generated_at_requires_iso_time_with_timezone(self):
        for invalid in ("2026-09-28", "2026-09-28T16:30:00", "not-a-date"):
            data = load_fixture("valid-multi-usage.json")
            data["generated_at"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                validate_document(data)


if __name__ == "__main__":
    unittest.main()


def test_current_schema_accepts_missing_or_empty_example_reading():
    for version,fixture in [('1.1','valid-reading-v1.1.json'),('1.2','valid-highlights-v1.2.json')]:
        for value in (None,'',' ',False):
            data=load_fixture(fixture)
            example=data['cards'][0]['content']['usages'][0]['example']
            if value is False:example.pop('reading')
            else:example['reading']=value
            validate_document(data)
