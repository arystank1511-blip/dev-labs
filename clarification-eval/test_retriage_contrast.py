import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prompt_check import read_rows
from retriage_contrast import prepare
from local_probe import load_prompts

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/"fixtures/retriage-contrast.jsonl"


class RetriageContrastTest(unittest.TestCase):
    def test_frozen_fixture_uses_actual_structured_format(self):
        gold=read_rows(FIXTURE)
        plain,structured=prepare(gold)
        self.assertEqual(len(plain),16)
        self.assertEqual([r["id"] for r in plain],[r["id"] for r in structured])
        for row in structured:
            contract=gold[row["id"]]
            self.assertEqual(set(row),{"id","brief"})
            body=json.loads(row["brief"])
            self.assertEqual(body,{"original_request":contract["original_brief"],
                                   "explicit_user_responses":contract["responses"]})

    def test_missing_or_inconsistent_cell_rejected(self):
        gold=read_rows(FIXTURE)
        gold.pop(next(iter(gold)))
        with self.assertRaisesRegex(ValueError,"four"):
            prepare(gold)
        gold=read_rows(FIXTURE)
        gold[next(iter(gold))]["expected"]=[]
        with self.assertRaises(ValueError):
            prepare(gold)

    def test_cli_outputs_label_free_model_compatible_files(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            cmd=[sys.executable,str(ROOT/"retriage_contrast.py"),str(FIXTURE),str(out)]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(len(load_prompts(out/"plain.jsonl")),16)
            self.assertEqual(len(load_prompts(out/"structured.jsonl")),16)
