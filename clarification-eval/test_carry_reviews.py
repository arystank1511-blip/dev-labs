import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from answer_queue import answer_queue
from carry_reviews import carry
from slot_review import queue

ROOT=Path(__file__).resolve().parent


class CarryReviewsTest(unittest.TestCase):
    def setUp(self):
        self.req={k:{"id":k,"language":"ru","brief":f"Маршрут {k}"} for k in "abc"}
        self.pred={k:{"id":k,"predicted":["city"]} for k in "abc"}
        initial={r["id"]:r for r in queue(self.req,self.pred)}
        self.decisions={k:{"id":k,"fingerprint":initial[k]["fingerprint"],"selected":["city"],"reason":""} for k in "abc"}
        questions=answer_queue(self.req,self.pred,self.decisions)[0]
        self.answers={r["id"]:{"id":r["id"],"fingerprint":r["fingerprint"],
                               "answers":{"city":{"kind":"value","value":"Астана"}}} for r in questions}

    def test_changed_removed_new_do_not_rebind(self):
        new={"a":self.req["a"],"b":{**self.req["b"],"brief":"Изменился город"},
             "d":{"id":"d","language":"kk","brief":"Жаз."}}
        new_pred={k:v for k,v in self.pred.items() if k in new}
        decisions,answers,r=carry(self.req,self.pred,self.decisions,self.answers,new,new_pred)
        self.assertEqual([row["id"] for row in decisions],["a"])
        self.assertEqual(answers,[self.answers["a"]])
        self.assertEqual(r["pending_review"],["b","d"])
        self.assertEqual(r["removed_request_ids"],["c"])
        self.assertEqual([row["reason"] for row in r["quarantined"]],["changed_brief","request_removed"])

    def test_changed_proposal_invalidates_even_same_brief(self):
        new_pred={**self.pred,"a":{"id":"a","predicted":[]}}
        _,_,r=carry(self.req,self.pred,self.decisions,self.answers,self.req,new_pred)
        self.assertEqual(r["quarantined"][0]["reason"],"changed_proposed")
        self.assertTrue(r["quarantined"][0]["had_answers"])

    def test_cli_unchanged_copies_exact_answers(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name,rows in (("r",self.req.values()),("p",self.pred.values()),("d",self.decisions.values()),("a",self.answers.values())):
                (p/name).write_text("".join(json.dumps(r)+"\n" for r in rows))
            cmd=[sys.executable,str(ROOT/"carry_reviews.py"),str(p/"r"),str(p/"p"),str(p/"d"),str(p/"a"),
                 str(p/"r"),str(p/"p"),"--output",str(p/"out")]
            result=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            output=[json.loads(l) for l in (p/"out/answers.jsonl").read_text().splitlines()]
            self.assertEqual(output,list(self.answers.values()))
