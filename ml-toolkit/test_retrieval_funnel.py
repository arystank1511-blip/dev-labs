import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from retrieval_funnel import evaluate


STAGES=["retrieve","rerank","context"]
CASES=[dict(id="a",gold=["a","b"],stages=dict(retrieve=["x","a","b"],rerank=["b","x"],context=["x"])),
       dict(id="b",gold=["c"],stages=dict(retrieve=["x"],rerank=["x"],context=[])),
       dict(id="c",gold=["c"],stages=dict(retrieve=["c"],rerank=["c"],context=["c"]))]


class FunnelTests(unittest.TestCase):
    def test_first_loss_and_survival(self):
        r=evaluate(CASES,STAGES)
        self.assertEqual(r["gold_total"],4)
        self.assertEqual([d["first_exhausted_stage"] for d in r["details"]],["context","retrieve",None])
        self.assertEqual(r["stages"]["rerank"]["gold_lost_here"],1)
        self.assertEqual(r["stages"]["context"]["hit_cases"],1)

    def test_invalid_addition_or_missing_stage(self):
        with self.assertRaises(ValueError):
            evaluate([dict(id="a",gold=["a"],stages=dict(retrieve=["x"],rerank=["a"],context=[]))],STAGES)
        with self.assertRaises(ValueError):evaluate(CASES,["retrieve","rerank"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"capture"
            p.write_text("".join(json.dumps(r)+"\n" for r in CASES))
            r=subprocess.run([sys.executable,str(Path(__file__).with_name("retrieval_funnel.py")),
                              str(p),"--stages",*STAGES],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["stages"]["context"]["exhausted_here"],1)
