"""Exercise public CLI contracts and filesystem behavior in a fresh directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class CLIIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)

    def invoke(self,mod,*args):
        return subprocess.run([sys.executable,str(ROOT/mod),*map(str,args)],
                              capture_output=True,text=True,encoding="utf-8",timeout=10)

    def put(self,name,content):
        path=self.d/name
        path.write_text(content,encoding="utf-8")
        return path

    def test_cutoff_cli_outputs_consistent_json_and_html(self):
        output=self.d/"sweep"
        result=self.invoke("retrieval_cutoffs.py",ROOT/"fixtures/retrieval-ru-kk.jsonl",
                           output,"--ks",1,2,3)
        self.assertEqual(result.returncode,0,result.stderr)
        report=json.loads((output/"report.json").read_text())
        self.assertEqual(report["points"][-1]["overall"]["all"],2)
        self.assertIn("2 / 4 cases",(output/"dashboard.html").read_text())
        first=(output/"report.json").read_bytes()
        retry=self.invoke("retrieval_cutoffs.py",ROOT/"fixtures/retrieval-ru-kk.jsonl",output)
        self.assertEqual(retry.returncode,2)
        self.assertEqual(first,(output/"report.json").read_bytes())

    def test_contract_cli_distinguishes_bad_data_from_bad_schema(self):
        rows=self.put("rows.jsonl",'{"id":7,"id":"q"}\n{"id":"ok"}\n')
        schema=self.put("schema.json",'{"id":"string"}')
        result=self.invoke("jsonl_contract.py",rows,schema)
        self.assertEqual(result.returncode,1)
        self.assertEqual(json.loads(result.stdout)["invalid"],1)
        bad=self.put("bad.json",'{"id":"string","id":"integer"}')
        self.assertEqual(self.invoke("jsonl_contract.py",rows,bad).returncode,2)

    def test_lexical_cli_does_not_fabricate_candidate(self):
        corpus=self.put("docs.jsonl",'{"id":"d","text":"Мектеп көрмесі"}\n')
        queries=self.put("queries.jsonl",'{"id":"q","text":"кітапхана"}\n')
        result=self.invoke("bm25_search.py",corpus,queries)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["ranked"],[])
