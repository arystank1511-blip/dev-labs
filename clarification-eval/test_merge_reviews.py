import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from slot_review import queue
from merge_reviews import merge

ROOT=Path(__file__).resolve().parent


class MergeReviewTest(unittest.TestCase):
    def setUp(self):
        self.req={k:{"id":k,"brief":"Запрос","language":"ru"} for k in "ab"}
        self.pred={k:{"id":k,"predicted":["city"]} for k in "ab"}
        self.rows=queue(self.req,self.pred)
        self.a=self.d(0,["city"],"")
        self.b=self.d(1,[],"Not needed")

    def d(self,i,slots,reason):
        row=self.rows[i]
        return {"id":row["id"],"fingerprint":row["fingerprint"],"selected":slots,"reason":reason}

    def test_union_and_duplicate_are_not_conflicts(self):
        merged,conflicts=merge(self.rows,[{"a":self.a},{"a":self.a,"b":self.b}])
        self.assertEqual(merged,[self.a,self.b])
        self.assertFalse(conflicts)

    def test_conflict_excluded_until_explicit_resolution(self):
        changed=self.d(0,["budget"],"Limit required")
        merged,conflicts=merge(self.rows,[{"a":self.a},{"a":changed,"b":self.b}])
        self.assertEqual(merged,[self.b])
        self.assertEqual(conflicts[0]["alternatives"],[self.a,changed])
        chosen=self.d(0,["budget"],"Reviewed both alternatives; exact budget missing")
        merged,conflicts=merge(self.rows,[{"a":self.a},{"a":changed,"b":self.b}],{"a":chosen})
        self.assertEqual(merged,[chosen,self.b])
        self.assertFalse(conflicts)

    def test_stale_and_spurious_resolution_invalid(self):
        with self.assertRaises(ValueError):
            merge(self.rows,[{"a":{**self.a,"fingerprint":"stale"}}])
        with self.assertRaisesRegex(ValueError,"non-conflicting"):
            merge(self.rows,[{"a":self.a}],{"a":self.a})

    def test_cli_partial_result_does_not_emit_conflicting_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for name,rows in (("req",self.req.values()),("pred",self.pred.values()),
                              ("first",[self.a]),("second",[self.d(0,[],"not needed"),self.b])):
                (p/name).write_text("".join(json.dumps(r)+"\n" for r in rows))
            cmd=[sys.executable,str(ROOT/"merge_reviews.py"),str(p/"req"),str(p/"pred"),
                 str(p/"first"),str(p/"second"),"--output",str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads((p/"out/decisions.jsonl").read_text()),self.b)
            self.assertEqual(json.loads((p/"out/conflicts.jsonl").read_text())["id"],"a")
