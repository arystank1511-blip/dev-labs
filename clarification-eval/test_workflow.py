import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT,
                          text=True, capture_output=True)


class WorkflowTests(unittest.TestCase):
    def test_one_command_exports_only_prompts_and_exact_baseline(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "output"
            result = cli("prepare.py", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            prompts = [json.loads(line) for line in (out / "prompts.jsonl").read_text(
                encoding="utf-8").splitlines()]
            self.assertEqual(len(prompts), 12)
            self.assertTrue(all(set(row) == {"id", "brief"} for row in prompts))
            self.assertEqual(len({row["id"] for row in prompts}), 12)
            baseline = [json.loads(line) for line in (out / "never-ask.jsonl").read_text(
                encoding="utf-8").splitlines()]
            self.assertEqual(baseline, [{"id": row["id"], "predicted": []} for row in prompts])
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual((report["cases"], report["exact"], report["fn"], report["fp"]),
                             (12, 4, 8, 0))
            for lang in ("ru", "kk"):
                self.assertEqual(report["by_language"][lang]["exact"], 2)
                self.assertEqual(report["by_language"][lang]["fn"], 4)
            self.assertEqual(cli("prepare.py", out).returncode, 2)

    def test_regression_gate_catches_kk_even_when_overall_exact_is_flat(self):
        result = cli("eval.py", "expected.jsonl", "predicted.jsonl",
                     "--baseline", "baseline.jsonl", "--fail-on-regression")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["delta"]["exact"], 0)
        self.assertEqual(report["regression_gate"], {"passed": False, "regressions": [
            {"language": "kk", "metric": "exact", "delta": -1},
            {"language": "kk", "metric": "fp", "delta": 1},
        ]})

    def test_gate_passes_no_change_and_reports_invalid_use_separately(self):
        result = cli("eval.py", "expected.jsonl", "baseline.jsonl",
                     "--baseline", "baseline.jsonl", "--fail-on-regression")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["regression_gate"]["passed"])
        result = cli("eval.py", "expected.jsonl", "baseline.jsonl", "--fail-on-regression")
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires --baseline", result.stderr)
