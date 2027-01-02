import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prompt_check import read_rows
from retriage_eval import evaluate,compare

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/"fixtures/retriage-contrast.jsonl"


class RetriageEvalTest(unittest.TestCase):
    def setUp(self):
        self.gold=read_rows(FIXTURE)

    def test_never_ask_misses_all_remaining_but_correct_on_complete(self):
        report=evaluate(self.gold,{k:{"predicted":[]} for k in self.gold})
        self.assertEqual(report["groups"]["overall"]["exact"],8)
        self.assertEqual(report["groups"]["overall"]["missed_remaining"],8)
        self.assertEqual(report["both_stage_exact"],0)

    def test_reask_every_initial_slot_not_a_success(self):
        report=evaluate(self.gold,{k:{"predicted":r["initial_slots"]} for k,r in self.gold.items()})
        self.assertEqual(report["groups"]["overall"]["missed_remaining"],0)
        self.assertEqual(report["groups"]["overall"]["reasked_answered"],24)
        self.assertEqual(report["groups"]["overall"]["exact"],0)

    def test_exact_control_distinct_unrelated_and_missing(self):
        p={k:{"predicted":r["expected"]} for k,r in self.gold.items()}
        self.assertEqual(evaluate(self.gold,p)["both_stage_exact"],8)
        bad={**p,next(iter(p)):{"predicted":["other"]}}
        result=compare(self.gold,p,bad)
        self.assertEqual(result["right_minus_left"]["overall"]["unrelated_requested"],1)
        self.assertEqual(result["right_minus_left"]["overall"]["missed_remaining"],1)
        with self.assertRaises(ValueError): evaluate(self.gold,{})

    def test_cli_complete_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            a.write_text("".join(json.dumps({"id":k,"predicted":[]})+"\n" for k in self.gold))
            b.write_text("".join(json.dumps({"id":k,"predicted":r["expected"]})+"\n" for k,r in self.gold.items()))
            result=subprocess.run([sys.executable,str(ROOT/"retriage_eval.py"),str(FIXTURE),str(a),"--right",str(b)],
                                  text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["both_stage_exact_delta"],8)
