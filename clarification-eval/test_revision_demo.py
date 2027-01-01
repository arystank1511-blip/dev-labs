import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class RevisionDemoTest(unittest.TestCase):
    def test_cli_records_changed_pending_and_clean_local_audits(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"demo"
            cmd=[sys.executable,str(ROOT/"revision_demo.py"),str(out)]
            result=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            summary=json.loads(result.stdout)
            self.assertTrue(summary["fictional_controls_only"])
            self.assertFalse(summary["execution_authorized"])
            self.assertEqual(summary["before"]["retriage_prompts"],4)
            self.assertEqual(summary["after"]["retriage_prompts"],1)
            self.assertEqual(summary["migration"]["carried_reviews"],1)
            self.assertEqual(len(summary["migration"]["quarantined"]),3)
            self.assertEqual(len(summary["after"]["pending_review"]),3)
            self.assertTrue(summary["before_audit"]["valid"])
            self.assertTrue(summary["after_audit"]["valid"])
            self.assertIn("FICTIONAL",(out/"README.txt").read_text())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
