import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prompt_check import check, read_rows

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
CONTRACTS = FIXTURES / "prompt-contracts.jsonl"


class PromptCheckTest(unittest.TestCase):
    def cli(self, output):
        return subprocess.run(
            [sys.executable, str(ROOT / "prompt_check.py"), str(CONTRACTS), str(output)],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_good_cli(self):
        result = self.cli(FIXTURES / "prompt-good.jsonl")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], 4)
        self.assertEqual(report["by_language"]["kk"], {"passed": 2, "total": 2})

    def test_bad_cli_reports_each_failure(self):
        result = self.cli(FIXTURES / "prompt-bad.jsonl")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], 0)
        failures = {row["id"]: row for row in report["failures"]}
        self.assertEqual(failures["p01"]["missing_literals"], ["2027-01-18"])
        self.assertEqual(failures["p02"]["unexpected_iso_dates"], [])
        self.assertEqual(failures["p03"]["missing_literals"], [])
        self.assertEqual(failures["p03"]["unexpected_iso_dates"], ["2027-01-18"])
        self.assertEqual(failures["p04"]["missing_literals"], ["[күн]"])

    def test_duplicate_cli_is_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "output.jsonl"
            path.write_text('{"id":"p01","prompt":"x"}\n' * 2, encoding="utf-8")
            result = self.cli(path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate id", result.stderr)

    def test_missing_and_unexpected_output_ids_are_invalid(self):
        contracts = read_rows(CONTRACTS)
        outputs = read_rows(FIXTURES / "prompt-good.jsonl")
        outputs["other"] = outputs.pop("p04")
        with self.assertRaisesRegex(ValueError, "missing outputs.*p04.*unexpected outputs.*other"):
            check(contracts, outputs)

    def test_date_prefix_does_not_count_as_retention(self):
        contracts = {"p01": {"language": "ru", "required": ["2027-01-18"]}}
        outputs = {"p01": {"prompt": "2027-01-180"}}
        self.assertEqual(check(contracts, outputs)["failures"][0]["missing_literals"], ["2027-01-18"])

    def test_empty_prompt_is_invalid(self):
        outputs = read_rows(FIXTURES / "prompt-good.jsonl")
        outputs["p02"]["prompt"] = " "
        with self.assertRaisesRegex(ValueError, "p02: prompt"):
            check(read_rows(CONTRACTS), outputs)


if __name__ == "__main__":
    unittest.main()
