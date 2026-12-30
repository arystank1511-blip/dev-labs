import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from resume_brief import handoff
from retriage_pack import pack
from retriage_review import inspect

ROOT=Path(__file__).resolve().parent


class RetriageReviewTest(unittest.TestCase):
    def setUp(self):
        req={k:{"language":"kk","brief":"Жаз."} for k in "abc"}
        self.h=handoff(req,{"a":{"predicted":["city"]},"b":{"predicted":["source"]}},
                       {"a":{"answers":{"city":{"kind":"value","value":"Астана"}}}})
        prompts,manifest=pack(self.h)
        self.prompts=[(r["id"],r["brief"]) for r in prompts]
        self.manifest={r["id"]:r for r in manifest}

    def test_repeat_new_and_excluded_cases_stay_visible(self):
        r=inspect(self.h,self.prompts,self.manifest,{"a":{"predicted":["city","budget"]}})
        self.assertEqual(r["rows"][0]["repeated_answered_slots"],["city"])
        self.assertEqual(r["rows"][0]["new_slots"],["budget"])
        self.assertEqual(r["rows"][1]["state"],"excluded_waiting_for_answers")
        self.assertEqual(r["rows"][2]["state"],"excluded_review_missing_prediction")
        self.assertTrue(r["advisory_only"])

    def test_stale_pack_and_excluded_prediction_are_invalid(self):
        with self.assertRaisesRegex(ValueError,"excluded"):
            inspect(self.h,self.prompts,self.manifest,{"b":{"predicted":[]}})
        self.h["rows"][0]["original_brief"]="Жаңа тапсырма"
        with self.assertRaisesRegex(ValueError,"match"):
            inspect(self.h,self.prompts,self.manifest,{})

    def test_cli_missing_prediction_vs_no_questions(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"h").write_text(json.dumps(self.h))
            subprocess.run([sys.executable,str(ROOT/"retriage_pack.py"),str(p/"h"),str(p/"pack")],capture_output=True)
            pred=p/"pred"
            pred.touch()
            cmd=[sys.executable,str(ROOT/"retriage_review.py"),str(p/"h"),str(p/"pack"),str(pred)]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            pred.write_text(json.dumps({"id":"a","predicted":[]})+"\n")
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["rows"][0]["state"],"review_no_questions")
