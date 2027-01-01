import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from transcript_retrieval_demo import run
from transcript_retrieval_dashboard import render


class DashboardTests(unittest.TestCase):
    def test_actual_report_and_escaping(self):
        r=run();page=render(r)
        self.assertIn("6/6",page)
        self.assertIn("capture_fact_unavailable",page)
        self.assertIn("kk-check",page)
        cfg=r["configurations"]["word-1"]
        for capture in cfg["captures"].values():capture["details"][0]["id"]="<script>"
        page=render(r)
        self.assertNotIn("<script>",page)
        self.assertIn("&lt;script&gt;",page)

    def test_cli_non_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"report.json",Path(tmp)/"view.html"
            p.write_text(json.dumps(run()))
            command=[sys.executable,str(Path(__file__).with_name("transcript_retrieval_dashboard.py")),str(p),str(q)]
            x=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            page=q.read_text()
            self.assertIn("Transcript retrieval review",page)
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,2)
            self.assertEqual(q.read_text(),page)
