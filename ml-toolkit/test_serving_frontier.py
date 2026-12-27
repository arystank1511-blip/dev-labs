import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from serving_frontier import compare


def rows(name,flags,ms,cost):
    return [dict(config=name,case_id=str(i),passed=str(flag),latency_ms=str(ms[i]),
                 cost_units=str(cost)) for i,flag in enumerate(flags)]


class FrontierTests(unittest.TestCase):
    def test_frontier_tradeoffs_and_failed_latency(self):
        fast=rows("fast",[0,1],[100,5],1)
        accurate=rows("accurate",[1,1],[150,150],2)
        worse=rows("worse",[0,1],[110,110],2)
        same=rows("same",[0,1],[100,100],1)
        result=compare(fast+accurate+worse+same)
        self.assertEqual(result["frontier"],["accurate","fast","same"])
        worse_result=next(r for r in result["configurations"] if r["config"]=="worse")
        self.assertEqual(worse_result["dominated_by"],["fast","same"])
        self.assertEqual(compare(fast+accurate,min_pass_rate=.75)["frontier"],["accurate"])
        self.assertEqual(compare(fast+accurate,min_pass_rate=.75,max_p95_ms=100)["frontier"],[])
        fast_result=next(r for r in result["configurations"] if r["config"]=="fast")
        self.assertEqual(fast_result["p95_ms"],100)

    def test_unmatched_and_invalid(self):
        valid=rows("a",[1,1],[1,2],0)
        for sample in (valid+rows("b",[1],[1],0),valid+valid,
                       rows("a",[2],[1],0),rows("a",[1],[float("inf")],0)):
            with self.assertRaises(ValueError):
                compare(sample)

    def test_cli_reports_no_feasible_frontier(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"quality.csv"
            path.write_text("config,case_id,passed,latency_ms,cost_units\na,one,0,20,0\n")
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("serving_frontier.py")),
                                   str(path),"--min-pass-rate","1"],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads(result.stdout)["frontier"],[])
