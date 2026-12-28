import json
from pathlib import Path
import subprocess
import sys
import unittest

from clause_evidence import inspect
from prompt_check import read_rows

ROOT = Path(__file__).resolve().parent


class ClauseEvidenceTest(unittest.TestCase):
    def test_alternatives_boundaries_and_casefold(self):
        c = {"a": {"language": "kk", "clauses": {"storage": ["URL-де", "URL ішінде"], "absence": ["ойдан қоспа"]}}}
        r = inspect(c, {"a": {"prompt": "URL-ДЕ сақта. Ойдан қоспаңыз."}})
        self.assertEqual(r["rows"][0]["matches"], {"storage": ["URL-де"]})
        self.assertEqual(r["rows"][0]["missing_surface_evidence"], ["absence"])
        self.assertTrue(r["diagnostic_only"])

    def test_exact_phrase_can_be_negated(self):
        c = {"a": {"language": "ru", "clauses": {"storage": ["фильтры сохраняются"]}}}
        r = inspect(c, {"a": {"prompt": "Неверно, что фильтры сохраняются."}})
        self.assertEqual(r["groups"]["overall"]["evidence_found"], 1)
        self.assertTrue(r["diagnostic_only"])

    def test_fixture_actual_cli_and_missing_url_clause(self):
        result = subprocess.run([sys.executable, str(ROOT/"clause_evidence.py"),
                                 str(ROOT/"fixtures/review-clauses.jsonl"),
                                 str(ROOT/"results/qwen-dialogue-2026-12-27/dialogue/outputs.jsonl")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        row = next(r for r in report["rows"] if r["id"] == "r02-indirect")
        self.assertIn("filter_storage", row["missing_surface_evidence"])
        self.assertIn("no_features", row["missing_surface_evidence"])

    def test_invalid_labels_and_incomplete_inputs(self):
        c = {"a": {"language": "ru", "clauses": {"x": ["..."]}}}
        with self.assertRaises(ValueError):
            inspect(c, {"a": {"prompt": "hi"}})
        with self.assertRaises(ValueError):
            inspect(c, {})
