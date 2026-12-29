import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from contrast_eval import evaluate
from prompt_check import read_rows

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/"fixtures/clarification-contrast-ru-kk.jsonl"


class ContrastEvalTest(unittest.TestCase):
    def setUp(self):
        self.gold=read_rows(FIXTURE)

    def test_fixture_and_exact_gold_control(self):
        self.assertEqual(len(self.gold),20)
        predicted={k:{"predicted":r["expected"]} for k,r in self.gold.items()}
        report=evaluate(self.gold,predicted)
        self.assertEqual(report["groups"]["overall"]["both_exact"],10)
        self.assertEqual(report["families"],5)
        self.assertEqual(len(report["fully_exact_families"]),5)

    def test_always_ask_detects_blocker_but_fails_contrast(self):
        p={k:{"predicted":[r["family"]]} for k,r in self.gold.items()}
        g=evaluate(self.gold,p)["groups"]["overall"]
        self.assertEqual(g["target_detected_when_blocked"],10)
        self.assertEqual(g["target_requested_when_allowed"],10)
        self.assertEqual(g["both_exact"],0)

    def test_unsupported_prediction_and_missing_cell_rejected(self):
        p={k:{"predicted":r["expected"]} for k,r in self.gold.items()}
        k=next(iter(p))
        p[k]={"predicted":["made-up"]}
        with self.assertRaises(ValueError): evaluate(self.gold,p)
        self.gold.pop(k)
        p.pop(k)
        with self.assertRaisesRegex(ValueError,"four"): evaluate(self.gold,p)

    def test_cli_never_ask_baseline_label_free(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"export"
            r=subprocess.run([sys.executable,str(ROOT/"prepare.py"),str(out),"--gold",str(FIXTURE)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertTrue(all(set(row)=={"id","brief"} for row in read_rows(out/"prompts.jsonl").values()))
            r=subprocess.run([sys.executable,str(ROOT/"contrast_eval.py"),str(FIXTURE),str(out/"never-ask.jsonl")],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["groups"]["overall"]["allowed_only_exact"],10)
