import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prompt_check import read_rows
from retriage_replay import replay

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/"fixtures/retriage-contrast.jsonl"


class RetriageReplayTest(unittest.TestCase):
    def setUp(self):
        self.gold=read_rows(FIXTURE)
        # Handwritten transport controls, not model captures.
        self.pred={k:{"id":k,"predicted":[]} for k in self.gold}
        self.trace={k:{"id":k,"response":'{"slots":[]}',"finish_reason":"stop"} for k in self.gold}

    def test_failed_row_excluded_from_comparison_but_visible_in_review(self):
        key=next(iter(self.gold))
        altered={**self.trace,key:{"id":key,"error":"synthetic failure","finish_reason":"length"}}
        preds={k:v for k,v in self.pred.items() if k!=key}
        report,review,_=replay(self.gold,self.trace,self.pred,altered,preds)
        self.assertFalse(report["complete_comparison"])
        self.assertIsNone(report["comparison"])
        self.assertIsNone(review[0]["proposed"])
        self.assertFalse(report["human_ratings_present"])

    def test_cli_emits_complete_ungraded_packet(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for arm in ("plain","structured"):
                folder=p/arm;folder.mkdir()
                for name,rows in (("trace.jsonl",self.trace),("predictions.jsonl",self.pred)):
                    (folder/name).write_text("".join(json.dumps(r)+"\n" for r in rows.values()))
            cmd=[sys.executable,str(ROOT/"retriage_replay.py"),str(FIXTURE),str(p/"plain"),str(p/"structured"),str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            report=json.loads((p/"out/comparison.json").read_text())
            self.assertEqual(report["comparison"]["left"]["groups"]["overall"]["exact"],8)
            self.assertFalse(report["human_ratings_present"])
            self.assertIn("Raw message",(p/"out/review.html").read_text())
