import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool_trace_contract import audit


PLAN=[dict(id="a",allowed=["search"],max_calls=2)]


def call(cid,tool="search"):return dict(event="call",call_id=cid,tool=tool)
def result(cid,status="ok"):return dict(event="result",call_id=cid,status=status)


class TraceTests(unittest.TestCase):
    def test_parallel_and_handled_error(self):
        r=audit(PLAN,[dict(id="a",events=[call("1"),call("2"),result("2","error"),result("1")])])
        self.assertTrue(r["healthy"])
        self.assertEqual(r["details"][0]["tool_errors"],1)
        self.assertEqual(r["details"][0]["completed"],2)

    def test_violations_and_missing(self):
        r=audit(PLAN,[dict(id="a",events=[result("1"),call("1"),call("1"),call("2","send")])])
        self.assertEqual([v["reason"] for v in r["details"][0]["violations"]],
                         ["result_without_open_call","duplicate_call_id","tool_not_allowed",
                          "call_budget_exceeded","unresolved_calls"])
        self.assertFalse(audit(PLAN,[])["healthy"])

    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"plan",Path(tmp)/"captures"
            p.write_text(json.dumps(PLAN[0])+"\n");q.write_text("")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("tool_trace_contract.py")),
                              str(p),str(q)],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["missing"],["a"])
