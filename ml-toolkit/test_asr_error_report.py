import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from asr_error_report import evaluate,edits


def row(key,lang,ref,hyp):return dict(id=key,language=lang,reference=ref,hypothesis=hyp)


class ASRTests(unittest.TestCase):
    def test_normalized_and_counts(self):
        rows=[row("a","ru","Привет, Мир!","привет мир"),row("b","kk","Бір екі үш","Бір төрт"),
              row("c","kk","","сөз")]
        report=evaluate(rows)
        self.assertEqual(report["overall"]["word"]["reference_units"],5)
        self.assertEqual(report["overall"]["word"]["errors"],3)
        self.assertEqual(report["by_language"]["kk"]["word"]["error_rate"],1)
        self.assertIsNone(report["details"][-1]["word"]["error_rate"])
        self.assertEqual(report["overall"]["empty_references"],1)
        self.assertGreater(evaluate(rows,True)["details"][0]["word"]["errors"],0)

    def test_edit_counts(self):
        for ref,hyp,n in (("ab","ac",1),("ab","a",1),("a","ab",1),("","abc",3)):
            r=edits(ref,hyp)
            self.assertEqual(r["errors"],n)
            self.assertEqual(sum(r[k] for k in ("substitutions","deletions","insertions")),n)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"pairs"
            p.write_text(json.dumps(row("a","kk","Мектеп","мектеп"))+"\n")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("asr_error_report.py")),
                              str(p)],capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertEqual(json.loads(x.stdout)["overall"]["word"]["errors"],0)
