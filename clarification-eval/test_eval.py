import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eval import compare, load, score


class EvaluationTests(unittest.TestCase):
    def test_missed_and_unneeded_slots(self):
        result = score({"a": {"format", "audience"}}, {"a": {"format", "tone"}})
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (1, 1, 1))
        self.assertEqual(result["exact"], 0)
        self.assertEqual(result["precision"], .5)
        self.assertEqual(result["recall"], .5)

    def test_complete_brief_needs_no_questions(self):
        result = score({"a": set()}, {"a": set()})
        self.assertEqual(result["exact"], 1)
        self.assertIsNone(result["precision"])
        self.assertIsNone(result["recall"])

    def test_missing_predictions_are_not_silently_ignored(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            score({"a": {"audience"}}, {"b": set()})

    def test_duplicate_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.jsonl"
            p.write_text('{"id":"a","expected":[]}\n{"id":"a","expected":[]}\n')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                load(p, "expected")

    def test_empty_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.jsonl"
            p.write_text("")
            with self.assertRaisesRegex(ValueError, "no cases"):
                load(p, "expected")

    def test_compare_reports_fixes_and_regressions_even_when_exact_count_is_unchanged(self):
        expected = {"a": {"format"}, "b": set(), "c": {"audience"}}
        base = {"a": set(), "b": set(), "c": {"tone"}}
        candidate = {"a": {"format"}, "b": {"audience"}, "c": set()}
        result = compare(expected, base, candidate)
        self.assertEqual(result["delta"]["exact"], 0)
        self.assertEqual(result["transitions"], {
            "fixed": ["a"], "regressed": ["b"], "changed_still_wrong": ["c"]})

    def test_compare_does_not_invent_a_delta_for_undefined_precision(self):
        result = compare({"a": {"format"}}, {"a": set()}, {"a": {"format"}})
        self.assertIsNone(result["delta"]["precision"])
        self.assertEqual(result["delta"]["recall"], 1)

    def test_compare_requires_both_files_to_cover_all_cases(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            compare({"a": set(), "b": set()}, {"a": set()}, {"a": set(), "b": set()})

    def test_cli_comparison_fixture(self):
        run = subprocess.run(
            [sys.executable, "eval.py", "expected.jsonl", "predicted.jsonl",
             "--baseline", "baseline.jsonl"],
            cwd=Path(__file__).parent, check=True, capture_output=True, text=True,
        )
        report = json.loads(run.stdout)
        self.assertEqual(report["transitions"]["fixed"], ["ru-missing-format"])
        self.assertEqual(report["transitions"]["regressed"], ["kk-complete"])
        self.assertEqual(report["delta"]["exact"], 0)

    def test_language_breakdown_for_comparison(self):
        run = subprocess.run(
            [sys.executable, "eval.py", "expected.jsonl", "predicted.jsonl",
             "--baseline", "baseline.jsonl", "--by-language"],
            cwd=Path(__file__).parent, check=True, capture_output=True, text=True,
        )
        groups = json.loads(run.stdout)["by_language"]
        self.assertEqual(groups["ru"]["delta"]["exact"], 1)
        self.assertEqual(groups["kk"]["delta"]["exact"], -1)
        self.assertEqual(groups["ru"]["candidate"]["cases"], 1)

    def test_language_metadata_is_required_only_when_requested(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.jsonl"
            p.write_text('{"id":"a","expected":[]}\n', encoding="utf-8")
            self.assertEqual(load(p, "expected"), {"a": set()})
            with self.assertRaisesRegex(ValueError, "language"):
                load(p, "expected", {})

    def test_language_breakdown_for_single_prediction(self):
        run = subprocess.run(
            [sys.executable, "eval.py", "expected.jsonl", "predicted.jsonl",
             "--by-language"], cwd=Path(__file__).parent,
            check=True, capture_output=True, text=True,
        )
        groups = json.loads(run.stdout)["by_language"]
        self.assertEqual(groups["ru"]["exact"], 1)
        self.assertEqual(groups["kk"]["fp"], 1)
