import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from dashboard import render

ROOT=Path(__file__).parent
class DashboardTest(unittest.TestCase):
    def test_cli_and_escape(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);out=d/"r.json";page=d/"index.html"
            r=subprocess.check_output([sys.executable,str(ROOT/"replay.py"),str(ROOT/"fixtures/events.jsonl"),str(ROOT/"fixtures/scenario.json")])
            out.write_bytes(r)
            subprocess.run([sys.executable,str(ROOT/"dashboard.py"),str(out),str(page)],check=True)
            s=page.read_text()
            self.assertEqual(s.count('class="slot"'),48)
            self.assertIn("19/24",s);self.assertIn("20/24",s)
            report=json.loads(r);report["changed_slots"][0]["sensor"]="<script>alert(1)</script>"
            self.assertIn("&lt;script&gt;",render(report));self.assertNotIn("<script>alert(1)",render(report))
