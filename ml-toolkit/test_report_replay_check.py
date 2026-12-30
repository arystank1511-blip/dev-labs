import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from report_replay_check import compare


class ReplayTests(unittest.TestCase):
    def test_precise_numeric_path(self):
        a={"run":[{"score":.5,"ok":True}]}
        b={"run":[{"ok":True,"score":.5001}]}
        tol=[dict(path=["run",0,"score"],atol=.001)]
        self.assertTrue(compare(a,b,tol)["match"])
        self.assertFalse(compare(a,b)["match"])
        b["run"][0]["ok"]=1
        self.assertEqual(compare(a,b,tol)["differences"],[dict(path=["run",0,"ok"],reason="type_change")])

    def test_missing_order_and_unused_tolerance(self):
        diff=compare({"a":[1,2],"b":0},{"a":[2,1],"c":0},[dict(path=["b"],atol=0)])
        self.assertEqual({r["reason"] for r in diff["differences"]},
                         {"missing_key","added_key","numeric_change","unused_tolerance"})
        self.assertFalse(compare(float("inf"),float("inf"))["match"])
        with self.assertRaises(ValueError):compare({}, {}, [dict(path=[False],atol=1)])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"reference",Path(tmp)/"replay"
            p.write_text('{"cases":4}');q.write_text('{"cases":3}')
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("report_replay_check.py")),
                              str(p),str(q)],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["differences"],[dict(path=["cases"],reason="numeric_change")])
