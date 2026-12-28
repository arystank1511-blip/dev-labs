import json
from pathlib import Path
import subprocess
import sys
import unittest

from diagnostic_transitions import compare

ROOT = Path(__file__).resolve().parent


class DiagnosticTransitionsTest(unittest.TestCase):
    def test_literal_fix_can_lose_clause_evidence(self):
        c = {"x": {"language":"ru", "form":"indirect", "required":["[дата]"]}}
        labels = {"x": {"language":"ru", "clauses":{"topic":["составь письмо"]}}}
        brief = {"x":{"brief":"Мне нужен промпт, составь письмо, [дата]."}}
        a = {"x":{"prompt":"составь письмо"}}
        b = {"x":{"prompt":"[дата]"}}
        r = compare(c, labels, brief, a, b)
        self.assertEqual(r["groups"]["overall"]["literal_false_to_true"],1)
        self.assertEqual(r["rows"][0]["lost_surface_matches"],["topic"])
        self.assertIn("right_literal_pass_with_missing_surface_evidence", r["rows"][0]["review_flags"])

    def test_actual_replay_and_echo(self):
        d = ROOT/"results/qwen-dialogue-2026-12-27"
        cmd = [sys.executable,str(ROOT/"diagnostic_transitions.py"),
               *(str(ROOT/"fixtures"/n) for n in ("review-contracts.jsonl","review-clauses.jsonl","review-briefs.jsonl")),
               str(d/"direct/outputs.jsonl"),str(d/"dialogue/outputs.jsonl")]
        r = subprocess.run(cmd,text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        report = json.loads(r.stdout)
        self.assertTrue(report["diagnostic_only"])
        rows = {row["id"]:row for row in report["rows"]}
        self.assertIn("right_indirect_echo",rows["k01-indirect"]["review_flags"])
        self.assertIn("right_orthography_flag",rows["r02-indirect"]["review_flags"])
        self.assertIn("filter_storage",rows["r02-indirect"]["lost_surface_matches"])
        self.assertEqual(report["groups"]["overall"]["literal_false_to_true"],2)
