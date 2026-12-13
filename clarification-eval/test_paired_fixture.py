import json
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "fixtures" / "paired-ru-kk.jsonl"


class PairedFixtureTests(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]

    def test_pairs_share_labels_and_language_balance(self):
        pairs = defaultdict(dict)
        for row in self.rows:
            self.assertEqual(row["id"], f'{row["language"]}-{row["pair"]}')
            self.assertNotIn(row["language"], pairs[row["pair"]])
            self.assertTrue(row["brief"].strip())
            pairs[row["pair"]][row["language"]] = row["expected"]
        self.assertEqual(len(pairs), 6)
        for pair in pairs.values():
            self.assertEqual(set(pair), {"ru", "kk"})
            self.assertEqual(pair["ru"], pair["kk"])
        self.assertEqual(sum(bool(x["ru"]) for x in pairs.values()), 4)

    def test_cli_reports_both_groups_with_known_smoke_predictions(self):
        with tempfile.TemporaryDirectory() as temp:
            before = Path(temp) / "before.jsonl"
            after = Path(temp) / "after.jsonl"
            for file, use_gold in [(before, False), (after, True)]:
                lines = [
                    json.dumps({"id": r["id"], "predicted": r["expected"] if use_gold else []})
                    for r in self.rows
                ]
                file.write_text("\n".join(lines) + "\n", encoding="utf-8")
            scored = subprocess.run(
                [sys.executable, str(ROOT / "eval.py"), str(FIXTURE), str(after),
                 "--baseline", str(before), "--by-language"],
                capture_output=True, text=True, check=True,
            )
        result = json.loads(scored.stdout)
        self.assertEqual(result["candidate"]["exact"], 12)
        self.assertEqual(result["baseline"]["fn"], 8)
        self.assertEqual(result["baseline"]["exact"], 4)
        for language in ["ru", "kk"]:
            report = result["by_language"][language]
            self.assertEqual(report["candidate"]["cases"], 6)
            self.assertEqual(report["delta"]["exact"], 4)


if __name__ == "__main__":
    unittest.main()
