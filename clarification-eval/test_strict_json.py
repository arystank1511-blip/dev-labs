import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from strict_json import loads
from prompt_check import read_rows
from local_probe import parse as parse_slots
from prompt_probe import parse as parse_prompt

ROOT=Path(__file__).resolve().parent


class StrictJsonTest(unittest.TestCase):
    def test_nested_duplicate_and_nonfinite_rejected(self):
        for raw in ('{"answers":{"city":1,"city":2}}','{"value":NaN}','{"value":Infinity}'):
            with self.assertRaises(ValueError): loads(raw)
        self.assertEqual(loads('{"text":"Қала","value":2}'),{"text":"Қала","value":2})

    def test_duplicate_model_payload_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
            parse_slots('{"slots":["city"],"slots":[]}')
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
            parse_prompt('{"prompt":"first","prompt":"second"}')

    def test_duplicate_row_key_has_line_context(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"rows.jsonl"
            p.write_text('{"id":"a","id":"b"}\n')
            with self.assertRaisesRegex(ValueError,r":1: duplicate JSON key: id"):
                read_rows(p)

    def test_eval_cli_rejects_overwritten_gold_labels(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"g").write_text('{"id":"x","expected":["city"],"expected":[]}\n')
            (p/"p").write_text('{"id":"x","predicted":[]}\n')
            r=subprocess.run([sys.executable,str(ROOT/"eval.py"),str(p/"g"),str(p/"p")],
                             text=True,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("duplicate JSON key",r.stderr)
