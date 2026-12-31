import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from transcript_phrase_audit import evaluate


def target(id,accepted,forbidden=None):return dict(id=id,accepted=accepted,forbidden=forbidden or [])
def row(text,targets):return dict(id="a",language="kk",hypothesis=text,targets=targets)


class PhraseTests(unittest.TestCase):
    def test_alternatives_and_boundaries(self):
        r=evaluate([row("Мектепте 15 сабақ, 12.5 балл",[target("count",["15","он бес"]),
                   target("digit",["5"]),target("decimal",["12.5"],["12,5"])])])
        self.assertEqual(r["overall"]["retained"],2)
        self.assertEqual(r["overall"]["missing"],1)
        self.assertEqual(evaluate([row("15", [target("digit",["5"])])])["overall"]["missing"],1)
        self.assertTrue(evaluate([row("ОН БЕС сабақ",[target("count",["15","он бес"])])])["passed"])

    def test_wrong_variant_even_when_correct_exists(self):
        r=evaluate([row("15 and 50",[target("count",["15"],["50"])])])
        self.assertEqual(r["overall"]["conflicting"],1)
        self.assertTrue(r["details"][0]["checks"][0]["accepted_seen"])
        with self.assertRaises(ValueError):evaluate([row("X",[target("x",["X"],["x"])])])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"phrases";p.write_text(json.dumps(row("wrong",[target("critical",["correct"])]))+"\n")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("transcript_phrase_audit.py")),
                              str(p)],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["overall"]["missing"],1)
