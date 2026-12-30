import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from local_probe import load_prompts
from prompt_check import read_rows

ROOT=Path(__file__).resolve().parent


class WorkflowDemoTest(unittest.TestCase):
    def test_one_command_demo_replays_full_state_flow(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"demo"
            cmd=[sys.executable,str(ROOT/"workflow_demo.py"),str(out)]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            summary=json.loads(r.stdout)
            self.assertTrue(summary["fictional_controls_only"])
            self.assertFalse(summary["execution_authorized"])
            self.assertEqual(summary["first_pending"],["fictional-unreviewed"])
            self.assertEqual(summary["retriage_ready"],2)
            self.assertEqual([key for key,_ in load_prompts(out/"07-retriage-prompts.jsonl")],
                             ["fictional-budget","fictional-allowed"])
            report=json.loads((out/"second-review.json").read_text())
            rows={r["id"]:r for r in report["rows"]}
            self.assertEqual(rows["fictional-budget"]["repeated_answered_slots"],["budget"])
            self.assertEqual(rows["fictional-budget"]["new_slots"],["format"])
            self.assertEqual(rows["fictional-source"]["state"],"excluded_waiting_for_answers")
            self.assertEqual(rows["fictional-unreviewed"]["state"],"excluded_review_missing_prediction")
            self.assertEqual(len(read_rows(out/"10-second-review-queue.jsonl")),2)
            self.assertIn("FICTIONAL", (out/"README.txt").read_text())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
