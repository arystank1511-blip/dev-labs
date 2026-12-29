import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from scope_trust_demo import render


class ScopeTrustDemoTest(unittest.TestCase):
    def test_cli_and_rows(self):
        with tempfile.TemporaryDirectory() as root:
            dest=Path(root)/"new"
            p=Path(__file__).parent/"scope_trust_demo.py"
            subprocess.run([sys.executable,str(p),str(dest)],check=True,capture_output=True)
            report=json.loads((dest/"report.json").read_text())
            html=(dest/"index.html").read_text()
            self.assertEqual(html.count("<tr data-method="),72)
            self.assertIn("aria-live",html)
            report["methods"]["provenance"]["details"][0]["text"]="<img onerror=alert(1)>"
            self.assertIn("&lt;img",render(report))
            self.assertNotIn("<img onerror",render(report))
