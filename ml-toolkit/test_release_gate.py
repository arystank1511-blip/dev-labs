import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from release_gate import evaluate


def rule(key,path,op,value):
    return dict(id=key,report="qa",path=path,op=op,value=value)


class GateTests(unittest.TestCase):
    def test_fail_closed_types_and_missing(self):
        checks=[rule("a",["runs",0,"score"],"min",.8),rule("b",["ready"],"eq",True),
                rule("c",["count"],"min",1),rule("d",["absent"],"eq",None)]
        report=evaluate(checks,{"qa":{"runs":[{"score":.8}],"ready":1,"count":True}})
        self.assertEqual([r["reason"] for r in report["details"]],
                         ["passed","threshold","invalid_type","missing"])
        self.assertFalse(report["approved"])
        self.assertTrue(evaluate([rule("a",["x"],"eq",None)],{"qa":{"x":None}})["approved"])

    def test_validation(self):
        r=rule("a",["x"],"max",1)
        with self.assertRaises(ValueError):evaluate([r,r],{})
        with self.assertRaises(ValueError):evaluate([rule("b",[-1],"eq",1)],{})
        with self.assertRaises(ValueError):evaluate([rule("b",[],"max",float("nan"))],{})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"policy.json",Path(tmp)/"qa.json"
            p.write_text(json.dumps([rule("a",["failure"],"max",0)]))
            q.write_text('{"failure":1}')
            r=subprocess.run([sys.executable,str(Path(__file__).with_name("release_gate.py")),
                              str(p),f"qa={q}"],capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertFalse(json.loads(r.stdout)["approved"])
