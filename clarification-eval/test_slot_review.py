import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from slot_review import queue,apply

ROOT=Path(__file__).resolve().parent


class SlotReviewTest(unittest.TestCase):
    def setUp(self):
        self.requests={k:{"id":k,"language":"kk","brief":"Жаз."} for k in "ab"}
        self.predictions={"a":{"predicted":["budget"]}}
        self.rows=queue(self.requests,self.predictions)

    def decision(self,index,selected,reason=""):
        row=self.rows[index]
        return {"id":row["id"],"fingerprint":row["fingerprint"],"selected":selected,"reason":reason}

    def test_missing_prediction_never_grants_permission(self):
        self.assertIsNone(self.rows[1]["proposed"])
        review={"a":self.decision(0,["budget"])}
        output,pending=apply(self.rows,review)
        self.assertEqual(output,[{"id":"a","predicted":["budget"]}])
        self.assertEqual(pending,["b"])
        with self.assertRaisesRegex(ValueError,"reason"):
            apply(self.rows,{"b":self.decision(1,[])})

    def test_human_can_remove_or_add_slot_with_reason(self):
        output,pending=apply(self.rows,{"a":self.decision(0,["city"],"Budget delegated; city required."),
                                       "b":self.decision(1,[],"Manual inspection: all required data present.")})
        self.assertEqual(output,[{"id":"a","predicted":["city"]},{"id":"b","predicted":[]}])
        self.assertFalse(pending)

    def test_stale_or_unknown_review_rejected(self):
        review={"a":self.decision(0,["budget"])}
        self.requests["a"]["brief"]="Басқа тапсырма."
        with self.assertRaisesRegex(ValueError,"stale"):
            apply(queue(self.requests,self.predictions),review)
        with self.assertRaisesRegex(ValueError,"unknown"):
            apply(self.rows,{"x":review["a"]})

    def test_cli_partial_review_outputs_only_explicit_decisions(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name,rows in (("requests",list(self.requests.values())),("predictions",[{"id":"a","predicted":["budget"]}]),
                              ("decisions",[self.decision(0,["budget"])])):
                (p/name).write_text("".join(json.dumps(r)+"\n" for r in rows))
            cmd=[sys.executable,str(ROOT/"slot_review.py"),str(p/"requests"),str(p/"predictions"),
                 "--decisions",str(p/"decisions"),"--output",str(p/"reviewed")]
            result=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads((p/"reviewed").read_text()),{"id":"a","predicted":["budget"]})
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
