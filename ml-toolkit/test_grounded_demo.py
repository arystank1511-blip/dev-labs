import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class GroundedDemoTest(unittest.TestCase):
    def test_real_cli_outputs_and_no_overwrite(self):
        root=Path(__file__).parent
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"demo"
            command=[sys.executable,str(root/"grounded_demo.py"),str(out)]
            r=subprocess.run(command,capture_output=True,text=True,timeout=15)
            self.assertEqual(r.returncode,0,r.stderr)
            report=json.loads((out/"comparison.json").read_text())
            self.assertEqual(report["runs"]["e5"]["hitk"],6)
            self.assertEqual(report["runs"]["e5"]["grounding"]["claim_counts"]["unknown"],2)
            ctrl=json.loads((out/"manual-partial-full-control.json").read_text())
            self.assertEqual(ctrl["partial"]["macro_coverage"],.5)
            self.assertEqual(ctrl["full"]["macro_coverage"],1)
            routes=json.loads((out/"structured-route-decisions.json").read_text())["decisions"]
            self.assertEqual([r["decision"] for r in routes],["operates","not_operating","operates","not_operating"])
            audit=json.loads((out/"reference-oracle-audit.json").read_text())
            self.assertIn("oracle",audit["kind"])
            self.assertEqual(audit["valid_claims"],audit["claims"])
            self.assertIn("Grounding lab",(out/"dashboard.html").read_text())
            first=(out/"comparison.json").read_bytes()
            retry=subprocess.run(command,capture_output=True,text=True,timeout=15)
            self.assertEqual(retry.returncode,2)
            self.assertEqual(first,(out/"comparison.json").read_bytes())
