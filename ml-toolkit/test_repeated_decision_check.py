import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from repeated_decision_check import evaluate


GOLD=[dict(id=key,expected="answer") for key in ("stable","wrong","mixed","partial")]
RUNS=["1","2"]


def row(id,run,decision):
    return dict(id=id,run_id=run,status="error" if decision is None else "ok",decision=decision)


class RepeatTests(unittest.TestCase):
    def test_stability_correctness_and_missing(self):
        r=evaluate(GOLD,[row("stable","1","answer"),row("stable","2","answer"),
                         row("wrong","1","deny"),row("wrong","2","deny"),
                         row("mixed","1","answer"),row("mixed","2","deny"),
                         row("partial","2",None)],RUNS)
        self.assertEqual((r["always_correct"],r["stable_wrong"],r["unstable_observed"]),(1,1,1))
        self.assertEqual((r["expected_captures"],r["observed"],r["correct"]),(8,6,3))
        partial=next(d for d in r["details"] if d["id"]=="partial")
        self.assertEqual(partial["missing"],["1"])
        self.assertEqual(partial["errors"],["2"])

    def test_invalid_capture(self):
        for rows in ([row("extra","1","answer")],[row("stable","3","answer")],
                     [row("stable","1","answer")]*2):
            with self.assertRaises(ValueError):evaluate(GOLD,rows,RUNS)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"gold",Path(tmp)/"captures"
            p.write_text("".join(json.dumps(r)+"\n" for r in GOLD));q.write_text("")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("repeated_decision_check.py")),
                              str(p),str(q),"--runs",*RUNS],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["expected_captures"],8)
