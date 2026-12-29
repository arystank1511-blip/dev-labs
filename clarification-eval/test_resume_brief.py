import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from resume_brief import handoff

ROOT=Path(__file__).resolve().parent


class ResumeBriefTest(unittest.TestCase):
    def test_explicit_value_and_delegation_kept_separate(self):
        requests={"x":{"language":"ru","brief":"Сделай тестовый план."}}
        predictions={"x":{"predicted":["city","budget"]}}
        responses={"x":{"answers":{"city":{"kind":"value","value":"Астана"},"budget":{"kind":"delegated"}}}}
        report=handoff(requests,predictions,responses)
        self.assertTrue(report["retriage_required"])
        row=report["rows"][0]
        self.assertEqual(row["original_brief"],requests["x"]["brief"])
        self.assertEqual(row["user_responses"],responses["x"]["answers"])
        self.assertEqual(row["state"],"ready_for_retriage")

    def test_missing_prediction_vs_partial_answer(self):
        req={k:{"language":"kk","brief":"Жаз."} for k in "ab"}
        p={"a":{"predicted":["recipient","source"]}}
        answer={"a":{"answers":{"recipient":{"kind":"placeholder","value":"[аты]"}}}}
        rows=handoff(req,p,answer)["rows"]
        self.assertEqual(rows[0]["missing_slots"],["source"])
        self.assertEqual(rows[0]["state"],"waiting_for_answers")
        self.assertEqual(rows[1]["state"],"review_missing_prediction")

    def test_invalid_or_unrequested_answer_rejected(self):
        req={"a":{"language":"ru","brief":"x"}}
        p={"a":{"predicted":["city"]}}
        with self.assertRaises(ValueError):
            handoff(req,p,{"a":{"response":{"city":{"kind":"delegated"}}}})
        for invalid in ({"budget":{"kind":"delegated"}},{"city":{"kind":"value","value":" "}},{"city":{"kind":"delegated","value":"invented"}}):
            with self.assertRaises(ValueError):
                handoff(req,p,{"a":{"answers":invalid}})

    def test_cli_no_answers_keeps_case_waiting(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            (base/"requests").write_text(json.dumps({"id":"x","language":"ru","brief":"x"})+"\n")
            (base/"predictions").write_text(json.dumps({"id":"x","predicted":["city"]})+"\n")
            (base/"answers").touch()
            r=subprocess.run([sys.executable,str(ROOT/"resume_brief.py"),str(base/"requests"),
                              str(base/"predictions"),str(base/"answers")],capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads(r.stdout)["rows"][0]["missing_slots"],["city"])
