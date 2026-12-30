import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from decision_counterfactual import evaluate


PLAN=[dict(id="a",base="ru",variant="kk",expected_base="answer",expected_variant="answer",perturbation="translation"),
      dict(id="b",base="ru",variant="removed",expected_base="answer",expected_variant="abstain",perturbation="remove_evidence")]


def pred(id,decision):return dict(id=id,decision=decision)


class CounterfactualTests(unittest.TestCase):
    def test_wrong_invariance_does_not_pass(self):
        r=evaluate(PLAN,[pred("ru","abstain"),pred("kk","abstain"),pred("removed","answer")])
        self.assertEqual(r["both_correct"],0)
        self.assertTrue(all(d["relation_correct"] for d in r["details"]))
        self.assertFalse(r["passed"])
        self.assertTrue(evaluate(PLAN,[pred("ru","answer"),pred("kk","answer"),pred("removed","abstain")])["passed"])

    def test_missing_and_conflicting_plan(self):
        r=evaluate(PLAN,[pred("ru","answer"),pred("extra","answer")])
        self.assertEqual(r["missing"],["kk","removed"])
        self.assertEqual(r["unexpected"],["extra"])
        self.assertFalse(r["details"][0]["complete"])
        with self.assertRaises(ValueError):evaluate([PLAN[0],dict(PLAN[1],expected_base="abstain")],[])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"plan",Path(tmp)/"predictions"
            p.write_text("".join(json.dumps(r)+"\n" for r in PLAN));q.write_text("")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("decision_counterfactual.py")),
                              str(p),str(q)],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["pairs"],2)
