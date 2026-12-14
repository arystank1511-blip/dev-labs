import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "fixtures" / "paired-ru-kk.jsonl"


def dump(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


class PairReportTests(unittest.TestCase):
    def test_pair_report_exposes_difference_hidden_by_language_totals(self):
        gold = [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]
        pairs = sorted({row["pair"] for row in gold})
        with tempfile.TemporaryDirectory() as directory:
            a, b = (Path(directory) / f"{name}.jsonl" for name in ("a", "b"))
            for path, is_exact in [
                (a, lambda row: row["pair"] in pairs[:3]),
                (b, lambda row: (row["pair"] in pairs[:3]) == (row["language"] == "ru")),
            ]:
                dump(path, ({"id": r["id"], "predicted": r["expected"] if is_exact(r)
                             else r["expected"] + ["irrelevant_slot"]} for r in gold))
            result = self.run_cli(FIXTURE, b, "--baseline", str(a), "--by-language", "--by-pair")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["baseline"]["exact"], 6)
        self.assertEqual(report["candidate"]["exact"], 6)
        for language in ("ru", "kk"):
            self.assertEqual(report["by_language"][language]["baseline"]["exact"], 3)
            self.assertEqual(report["by_language"][language]["candidate"]["exact"], 3)
        self.assertEqual(report["by_pair"]["baseline"]["counts"]["both_exact"], 3)
        self.assertEqual(report["by_pair"]["candidate"]["counts"],
                         {"both_exact": 0, "ru_only": 3, "kk_only": 3, "neither_exact": 0})
        self.assertEqual(report["by_pair"]["candidate"]["pair_ids"]["ru_only"], pairs[:3])
        self.assertEqual(report["by_pair"]["delta"]["both_exact"], -3)

    def test_rejects_malformed_pairs_only_when_requested(self):
        ru = {"id": "ru-a", "language": "ru", "pair": "a", "expected": []}
        kk = {"id": "kk-a", "language": "kk", "pair": "a", "expected": []}
        for rows, error in [
            ([ru], "missing kk"),
            ([ru, dict(kk, language="ru")], "duplicate"),
            ([ru, dict(kk, language="en")], "unsupported language"),
            ([ru, dict(kk, expected=["date"])], "different gold slots"),
            ([ru, dict(kk, pair="")], "pair must be"),
        ]:
            with self.subTest(error=error), tempfile.TemporaryDirectory() as directory:
                gold, predicted = (Path(directory) / f"{name}.jsonl" for name in ("gold", "pred"))
                dump(gold, rows)
                dump(predicted, ({"id": r["id"], "predicted": []} for r in rows))
                self.assertEqual(self.run_cli(gold, predicted).returncode, 0)
                result = self.run_cli(gold, predicted, "--by-pair")
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertEqual(result.stdout, "")

    @staticmethod
    def run_cli(gold, predicted, *flags):
        return subprocess.run(
            [sys.executable, str(ROOT / "eval.py"), str(gold), str(predicted), *flags],
            capture_output=True, text=True, check=False,
        )
