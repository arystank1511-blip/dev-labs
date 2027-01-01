import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
DEMO=Path(__file__).with_name("demo.py")
class DemoTest(unittest.TestCase):
    def test_reproducible_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"run"
            r=subprocess.run([sys.executable,str(DEMO),str(path)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            report=json.loads(r.stdout)
            self.assertEqual(json.loads((path/"report.json").read_text()),report)
            self.assertEqual(report["early"]["items"][0]["balance"],7)
            self.assertEqual(report["after_late"]["items"][0]["balance"],9)
            self.assertTrue(report["rollback_unchanged"])
            self.assertTrue(report["replayed"]["replayed"])
            self.assertEqual(report["late"]["duplicates"],1)
            self.assertEqual(report["reconciliation"]["unknown"],2)
            self.assertEqual(report["integrity"]["events"],4)
