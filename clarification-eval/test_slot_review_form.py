from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from slot_review import queue
from slot_review_form import render

ROOT=Path(__file__).resolve().parent


class Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs=[]
    def handle_starttag(self,tag,attrs):
        if tag=="input":
            self.inputs.append(dict(attrs))


class SlotReviewFormTest(unittest.TestCase):
    def test_escaped_input_and_explicit_review(self):
        requests={"x":{"brief":"<script>alert(1)</script>","language":"ru"},
                  "y":{"brief":"Қала","language":"kk"}}
        rows={r["id"]:r for r in queue(requests,{"x":{"predicted":["city"]}})}
        html=render(rows)
        p=Inputs();p.feed(html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;",html)
        self.assertEqual(sum("checked" in r for r in p.inputs),1)
        confirmed=[r for r in p.inputs if r.get("class")=="confirmed"]
        self.assertEqual(len(confirmed),2)
        self.assertTrue(all("checked" not in r for r in confirmed))
        self.assertIn("Model proposal: unavailable",html)

    def test_tampered_fingerprint_rejected(self):
        row=queue({"x":{"brief":"x","language":"ru"}},{})[0]
        row["brief"]="changed"
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            render({"x":row})

    def test_cli_generates_portable_file_once(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            row=queue({"x":{"brief":"foo","language":"ru"}},{})[0]
            (p/"queue").write_text(json.dumps(row)+"\n")
            cmd=[sys.executable,str(ROOT/"slot_review_form.py"),str(p/"queue"),str(p/"page.html")]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertIn("Export reviewed decisions",(p/"page.html").read_text())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
