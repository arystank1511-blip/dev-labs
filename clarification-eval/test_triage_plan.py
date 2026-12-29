import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from triage_plan import build

ROOT=Path(__file__).resolve().parent


class TriagePlanTest(unittest.TestCase):
    def test_missing_not_equivalent_to_explicit_empty(self):
        req={"a":{"language":"ru","brief":"x"},"b":{"language":"kk","brief":"y"}}
        report=build(req,{"a":{"predicted":[]}})
        self.assertTrue(report["advisory_only"])
        self.assertEqual([r["status"] for r in report["rows"]],["review_no_questions","review_missing_prediction"])

    def test_localized_questions_use_stable_slot_order(self):
        req={"a":{"language":"kk","brief":"x"}}
        row=build(req,{"a":{"predicted":["recipient","budget"]}})["rows"][0]
        self.assertEqual([q["slot"] for q in row["questions"]],["budget","recipient"])
        self.assertIn("Қандай",row["questions"][0]["text"])
        self.assertEqual(row["status"],"review_questions")

    def test_cli_all_missing_exit_one(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"requests").write_text(json.dumps({"id":"x","language":"ru","brief":"foo"})+"\n")
            (p/"predictions").touch()
            result=subprocess.run([sys.executable,str(ROOT/"triage_plan.py"),str(p/"requests"),str(p/"predictions")],
                                  text=True,capture_output=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads(result.stdout)["rows"][0]["status"],"review_missing_prediction")

    def test_unknown_or_duplicate_slot_rejected(self):
        requests={"a":{"language":"ru","brief":"x"}}
        for invalid in ({"b":{"predicted":[]}},{"a":{"predicted":["budget","budget"]}}):
            with self.assertRaises(ValueError):
                build(requests,invalid)
