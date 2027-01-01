import json
from pathlib import Path
import subprocess
import sys
import unittest

from transcript_retrieval_demo import run


class DemoTests(unittest.TestCase):
    def test_fixed_fixture_controls(self):
        r=run()
        self.assertEqual(r["capture_kind"],"handwritten_transcript_perturbations_not_asr")
        self.assertEqual(r["transcript_errors"]["overall"]["utterances"],12)
        expected={"word-1":(5,4,5,3,2,2),"word-2":(5,5,6,3,2,3),
                  "char3-1":(5,4,5,4,3,3),"char3-2":(6,6,8,5,3,5)}
        for key,config in r["configurations"].items():
            ref,hyp=(config["captures"][name]["summary"] for name in ("reference","hypothesis"))
            values=tuple(s[metric] for s in (ref,hyp) for metric in
                         ("location_hits","complete_facts","retrieved_retained"))
            self.assertEqual(values,expected[key])
            self.assertEqual((ref["global_retained"],hyp["global_retained"]),(8,6))

    def test_actual_cli(self):
        x=subprocess.run([sys.executable,str(Path(__file__).with_name("transcript_retrieval_demo.py"))],
                         capture_output=True,text=True)
        self.assertEqual(x.returncode,0,x.stderr)
        d=json.loads(x.stdout)["configurations"]["char3-2"]["captures"]["hypothesis"]["details"]
        by_id={row["id"]:row for row in d}
        self.assertTrue(by_id["ru-timer"]["location_hit"])
        self.assertEqual(by_id["ru-timer"]["facts"][0]["attribution"],"capture_fact_unavailable")
        self.assertFalse(by_id["kk-check"]["location_hit"])
