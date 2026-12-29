import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from token_admission import evaluate


def row(config,case,prompt,output=5):
    return dict(config=config,case_id=case,prompt_tokens=str(prompt),
                requested_output=str(output),context_limit="20",output_limit="8")


class TokenTests(unittest.TestCase):
    def test_boundaries(self):
        r=evaluate([row("a","ru",15),row("a","kk",16),row("b","ru",10,9),row("b","kk",4)])
        self.assertEqual(r["configs"]["a"]["admitted"],1)
        self.assertEqual(r["configs"]["a"]["min_context_headroom"],-1)
        self.assertEqual(r["configs"]["b"]["details"][1]["reasons"],["output_limit"])
        self.assertFalse(r["all_admitted"])
        self.assertTrue(evaluate([row("a","ru",15)])["all_admitted"])

    def test_contract(self):
        with self.assertRaises(ValueError):evaluate([row("a","ru",1),row("b","kk",1)])
        with self.assertRaises(ValueError):evaluate([row("a","ru",-1)])
        with self.assertRaises(ValueError):evaluate([row("a","ru",1,0)])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"counts.csv"
            p.write_text("config,case_id,prompt_tokens,requested_output,context_limit,output_limit\na,q,18,4,20,5\n")
            r=subprocess.run([sys.executable,str(Path(__file__).with_name("token_admission.py")),
                              str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertFalse(json.loads(r.stdout)["all_admitted"])
