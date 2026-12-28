from html.parser import HTMLParser
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from review_form import render

ROOT = Path(__file__).resolve().parent


class FormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs = []
        self.scripts = 0

    def handle_starttag(self, tag, attrs):
        if tag == "input":
            self.inputs.append(dict(attrs))
        if tag == "script":
            self.scripts += 1


class ReviewFormTest(unittest.TestCase):
    def test_one_unselected_group_per_grade_and_safe_text(self):
        rows = {"review-a": {"id": "review-a", "brief": "<script>alert(1)</script>",
                            "A": "Жаз", "B": '"quote"'}}
        parser = FormParser()
        output = render(rows)
        parser.feed(output)
        self.assertEqual(parser.scripts, 1)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", output)
        self.assertEqual(len(parser.inputs), 12)
        self.assertEqual(len({i["name"] for i in parser.inputs}), 6)
        self.assertTrue(all("checked" not in i for i in parser.inputs))
        self.assertEqual(sum("required" in i for i in parser.inputs), 6)

    def test_key_metadata_rejected(self):
        row = {"id": "x", "brief": "x", "A": "a", "B": "b", "form": "direct"}
        with self.assertRaisesRegex(ValueError, "only id"):
            render({"x": row})

    def test_cli_creates_new_file_without_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            sheet, out = base/"sheet.jsonl", base/"review.html"
            sheet.write_text(json.dumps({"id":"x","brief":"Жаз","A":"a","B":"b"})+"\n")
            cmd = [sys.executable, str(ROOT/"review_form.py"), str(sheet), str(out)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertIn("Export scores.jsonl", out.read_text())
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
