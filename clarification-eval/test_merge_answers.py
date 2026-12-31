import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from answer_queue import answer_queue,collect
from slot_review import queue
from merge_answers import merge

ROOT=Path(__file__).resolve().parent


class MergeAnswersTest(unittest.TestCase):
    def setUp(self):
        self.req={"a":{"id":"a","language":"ru","brief":"Маршрут"}}
        self.pred={"a":{"id":"a","predicted":["city","budget"]}}
        initial=queue(self.req,self.pred)[0]
        self.d={"a":{"id":"a","fingerprint":initial["fingerprint"],"selected":["city","budget"],"reason":""}}
        self.fp=answer_queue(self.req,self.pred,self.d)[0][0]["fingerprint"]

    def bound(self,answers):
        return {"a":{"id":"a","fingerprint":self.fp,"answers":answers}}

    def test_nonoverlap_collects_both_explicit_values(self):
        a=self.bound({"city":{"kind":"value","value":"Астана"}})
        b=self.bound({"budget":{"kind":"delegated"}})
        merged,conflicts=merge(self.req,self.pred,self.d,[a,b,a])
        self.assertFalse(conflicts)
        h,_=collect(self.req,self.pred,self.d,{r["id"]:r for r in merged})
        self.assertEqual(h["rows"][0]["state"],"ready_for_retriage")

    def test_conflicting_slot_removed_but_other_value_retained(self):
        a=self.bound({"city":{"kind":"value","value":"Астана"}})
        b=self.bound({"city":{"kind":"value","value":"Алматы"},"budget":{"kind":"delegated"}})
        rows,conflicts=merge(self.req,self.pred,self.d,[a,b])
        self.assertEqual(rows[0]["answers"],{"budget":{"kind":"delegated"}})
        self.assertEqual(len(conflicts[0]["conflicts"]["city"]),2)
        rows,conflicts=merge(self.req,self.pred,self.d,[a,b],a)
        self.assertFalse(conflicts)
        self.assertEqual(rows[0]["answers"]["city"]["value"],"Астана")

    def test_stale_or_spurious_resolution_invalid(self):
        a=self.bound({"city":{"kind":"value","value":"Астана"}})
        with self.assertRaises(ValueError):
            merge(self.req,self.pred,self.d,[a],a)
        a["a"]["fingerprint"]="wrong"
        with self.assertRaisesRegex(ValueError,"stale"):
            merge(self.req,self.pred,self.d,[a])

    def test_cli_conflict_visible_and_omitted_from_answers(self):
        a=self.bound({"city":{"kind":"value","value":"Астана"}})
        b=self.bound({"city":{"kind":"value","value":"Алматы"}})
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name,rows in (("r",self.req.values()),("p",self.pred.values()),("d",self.d.values()),
                              ("a",a.values()),("b",b.values())):
                (p/name).write_text("".join(json.dumps(r)+"\n" for r in rows))
            cmd=[sys.executable,str(ROOT/"merge_answers.py"),str(p/"r"),str(p/"p"),str(p/"d"),str(p/"a"),str(p/"b"),"--output",str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual((p/"out/answers.jsonl").read_text(),"")
            self.assertEqual(json.loads((p/"out/conflicts.jsonl").read_text())["id"],"a")
