import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class CorrectionDemoTest(unittest.TestCase):
    def test_complete_fictional_demo_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"demo"
            cmd=[sys.executable,str(ROOT/"correction_demo.py"),str(out)]
            run=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr)
            summary=json.loads(run.stdout)
            self.assertTrue(summary["fictional_controls_only"])
            self.assertFalse(summary["execution_authorized"])
            self.assertEqual((summary["review_conflicts"],summary["answer_conflicts"],
                              summary["advanced"],summary["excluded"]),(1,1,1,1))
            pending=json.loads((out/"unresolved-handoff.json").read_text())["rows"][0]
            self.assertEqual(pending["missing_slots"],["city"])
            next_row=json.loads((out/"next-handoff.json").read_text())["rows"][0]
            self.assertEqual(next_row["original_brief"],"Составь маршрут в моём городе с точным бюджетом.")
            self.assertEqual(next_row["user_responses"]["city"]["value"],"Алматы")
            old=json.loads((out/"advance-history.json").read_text())["history"][0]
            self.assertEqual(old["previous_responses"]["city"]["value"],"Астана")
            self.assertIn("FICTIONAL", (out/"README.txt").read_text())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
