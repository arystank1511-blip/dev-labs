import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from answer_queue import answer_queue
from answer_form import render
from slot_review import queue

ROOT=Path(__file__).resolve().parent


class AnswerFormTest(unittest.TestCase):
    def setUp(self):
        r={"x":{"brief":"<script>no</script>","language":"kk"}}
        p={"x":{"predicted":["city"]}}
        q=queue(r,p)[0]
        d={"x":{"id":"x","fingerprint":q["fingerprint"],"selected":["city"],"reason":""}}
        self.row=answer_queue(r,p,d)[0][0]

    def test_escaped_text_and_no_default_response(self):
        html=render({"x":self.row})
        self.assertIn("&lt;script&gt;no&lt;/script&gt;",html)
        self.assertIn('<option value="">Жауап берілмеді</option>',html)
        self.assertNotIn(" selected",html)
        self.assertNotIn("Model proposal",html)

    def test_foreign_question_text_rejected(self):
        self.row["questions"][0]["text"]="Unreviewed prompt"
        with self.assertRaisesRegex(ValueError,"unexpected"):
            render({"x":self.row})

    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"q").write_text(json.dumps(self.row)+"\n")
            cmd=[sys.executable,str(ROOT/"answer_form.py"),str(p/"q"),str(p/"form.html")]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
