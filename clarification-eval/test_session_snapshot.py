import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from answer_queue import answer_queue
from session_snapshot import snapshot
from slot_review import queue

ROOT=Path(__file__).resolve().parent


class SessionSnapshotTest(unittest.TestCase):
    def setUp(self):
        self.req={k:{"id":k,"language":"ru","brief":"Маршрут"} for k in "abc"}
        self.pred={"a":{"id":"a","predicted":["city"]},"b":{"id":"b","predicted":[]}}
        initial={r["id"]:r for r in queue(self.req,self.pred)}
        self.d={k:{"id":k,"fingerprint":initial[k]["fingerprint"],"selected":self.pred[k]["predicted"],
                   "reason":""} for k in "ab"}
        fp=answer_queue(self.req,self.pred,self.d)[0][0]["fingerprint"]
        self.a={"a":{"id":"a","fingerprint":fp,"answers":{"city":{"kind":"value","value":"Астана"}}}}

    def test_partial_snapshot_keeps_unreviewed_and_exports_ready_only(self):
        files,report=snapshot(self.req,self.pred,self.d,self.a)
        self.assertFalse(report["execution_authorized"])
        self.assertEqual(report["pending_review"],["c"])
        self.assertEqual(report["retriage_prompts"],2)
        self.assertIn("answer.html",files)
        manifest=json.loads(files["snapshot-manifest.json"])
        self.assertEqual(set(manifest["files"]),set(files)-{"snapshot-manifest.json"})
        prompts=[json.loads(l) for l in files["retriage/prompts.jsonl"].splitlines()]
        self.assertEqual([p["id"] for p in prompts],["a","b"])

    def test_empty_review_does_not_generate_answer_form_or_pack(self):
        files,report=snapshot(self.req,self.pred,{}, {})
        self.assertNotIn("answer.html",files)
        self.assertEqual(files["retriage/prompts.jsonl"],b"")
        self.assertEqual(report["states"],{"review_missing_prediction":3})

    def test_cli_refuses_stale_input_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name,data in (("r",self.req.values()),("p",self.pred.values()),("d",self.d.values())):
                (p/name).write_text("".join(json.dumps(r)+"\n" for r in data))
            cmd=[sys.executable,str(ROOT/"session_snapshot.py"),str(p/"r"),str(p/"p"),"--decisions",str(p/"d"),
                 "--output",str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads((p/"out/summary.json").read_text())["retriage_prompts"],1)
            self.d["a"]["fingerprint"]="stale"
            (p/"d").write_text("".join(json.dumps(r)+"\n" for r in self.d.values()))
            cmd[-1]=str(p/"bad")
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,2,r.stderr)
            self.assertFalse((p/"bad").exists())
