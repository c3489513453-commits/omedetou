import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


FIXTURES = Path(__file__).parent / "fixtures"


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str):
        return subprocess.run([sys.executable, "-m", "omedetou_cards.cli", *args], capture_output=True, text=True, encoding="utf-8")

    def test_validate_reports_success_and_failure(self):
        ok = self.run_cli("validate", str(FIXTURES / "valid-multi-usage.json"))
        bad = self.run_cli("validate", str(FIXTURES / "invalid-scanned-page.json"))
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertNotEqual(bad.returncode, 0)

    def test_prepare_mineru_writes_unicode_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "envelope.json"
            args = ("prepare-mineru", str(FIXTURES / "mineru-sample.md"), "--title", "第三册12课", "--type", "ordinary_pdf", "--method", "mineru_text", "--output", str(output))
            first = self.run_cli(*args)
            second = self.run_cli(*args)
            forced = self.run_cli(*args, "--force")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(forced.returncode, 0, forced.stderr)
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(data["document"]["title"], "第三册12课")

    def test_default_output_stays_under_output_cards(self):
        result = self.run_cli("prepare-mineru", str(FIXTURES / "mineru-sample.md"), "--title", "sample", "--type", "ordinary_pdf", "--method", "mineru_text", "--force")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = Path(result.stdout.strip())
        self.assertEqual(output.parts[:2], ("output", "cards"))
        (Path.cwd() / output).unlink(missing_ok=True)
