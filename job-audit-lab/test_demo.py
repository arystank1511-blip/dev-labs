import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
class DemoTest(unittest.TestCase):
    def test_cli_replay(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"run"
            out=subprocess.run([sys.executable,str(Path(__file__).with_name("demo.py")),str(dest)],capture_output=True,text=True)
            self.assertEqual(out.returncode,0,out.stderr)
            r=json.loads((dest/"report.json").read_text())
            self.assertEqual(r["coverage"]["counts"],dict(success=4,missing=1,queued=1,pending=1,future=1))
            self.assertEqual(r["effects"]["slots"][0]["due_count"],0)
            self.assertEqual(r["effects"]["slots"][1]["duplicate_recorded"],["taskA"])
            self.assertEqual(r["effects"]["slots"][2]["unrecorded_due"],["taskB"])
            self.assertIsNone(r["effects"]["slots"][5]["due_count"])
            self.assertIn("Unknown",(dest/"report.html").read_text())
