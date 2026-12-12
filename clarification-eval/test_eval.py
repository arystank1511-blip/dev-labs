import tempfile
import unittest
from pathlib import Path

from eval import load, score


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
