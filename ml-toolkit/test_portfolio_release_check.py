import json
from pathlib import Path
import subprocess
import sys
import unittest


class PortfolioReleaseCheckTest(unittest.TestCase):
    def test_current_fixture_is_blocked_with_complete_capture(self):
        script=Path(__file__).parent/"portfolio_release_check.py"
        proc=subprocess.run([sys.executable,str(script)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,1,proc.stderr)
        output=json.loads(proc.stdout)["gate"]
        self.assertFalse(output["approved"])
        checks={r["id"]:r for r in output["details"]}
        self.assertTrue(checks["capture-complete"]["passed"])
        self.assertTrue(checks["scope-denominator"]["passed"])
        self.assertFalse(checks["no-regression"]["passed"])
        self.assertFalse(checks["ru-all-contrasts-correct"]["passed"])
        self.assertFalse(checks["kk-all-contrasts-correct"]["passed"])
