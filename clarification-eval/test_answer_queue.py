import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from answer_queue import answer_queue,collect
from slot_review import queue

ROOT=Path(__file__).resolve().parent


class AnswerQueueTest(unittest.TestCase):
    def setUp(self):
        self.req={k:{"id":k,"brief":"Жаз.","language":"kk"} for k in "abc"}
        self.pred={"a":{"id":"a","predicted":["city","budget"]},"b":{"id":"b","predicted":[]}}
        initial={r["id"]:r for r in queue(self.req,self.pred)}
        self.decisions={k:{"id":k,"fingerprint":initial[k]["fingerprint"],"selected":self.pred[k]["predicted"],
                           "reason":""} for k in "ab"}
        self.rows,_,_=answer_queue(self.req,self.pred,self.decisions)

    def answer(self):
        return {"a":{"id":"a","fingerprint":self.rows[0]["fingerprint"],
                     "answers":{"city":{"kind":"value","value":"Астана"}}}}

    def test_queue_excludes_unreviewed_and_no_questions(self):
        self.assertEqual([r["id"] for r in self.rows],["a"])
        h,pending=collect(self.req,self.pred,self.decisions,self.answer())
        self.assertEqual(pending,["c"])
        self.assertEqual(h["rows"][0]["missing_slots"],["budget"])
        self.assertEqual(h["rows"][1]["state"],"ready_for_retriage")
        self.assertEqual(h["rows"][2]["state"],"review_missing_prediction")

    def test_changed_selected_slot_set_invalidates_all_old_bound_answers(self):
        old=self.answer()
        self.decisions["a"]["selected"]=["city"]
        self.decisions["a"]["reason"]="Budget delegated in brief"
        with self.assertRaisesRegex(ValueError,"stale"):
            collect(self.req,self.pred,self.decisions,old)

    def test_answer_to_unreviewed_or_no_question_invalid(self):
        with self.assertRaisesRegex(ValueError,"unknown"):
            collect(self.req,self.pred,self.decisions,{"b":{"id":"b","fingerprint":"x","answers":{}}})

    def test_cli_bound_partial_answers_and_missing_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name,rows in (("r",self.req.values()),("p",self.pred.values()),("d",self.decisions.values()),
                              ("a",self.answer().values())):
                (p/name).write_text("".join(json.dumps(r)+"\n" for r in rows))
            cmd=[sys.executable,str(ROOT/"answer_queue.py"),str(p/"r"),str(p/"p"),str(p/"d"),
                 "--answers",str(p/"a"),"--output",str(p/"h")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads((p/"h").read_text())["rows"][0]["missing_slots"],["budget"])
