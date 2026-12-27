import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from index_sync_audit import audit


class IndexAuditTests(unittest.TestCase):
    def test_stale_orphan_missing_and_surplus_are_distinct(self):
        sources = [dict(id="a", sha256="a"*64, chunks=2),
                   dict(id="b", sha256="b"*64, chunks=0)]
        rows = [dict(id="1", doc_id="a", source_sha256="a"*64),
                dict(id="2", doc_id="a", source_sha256="c"*64),
                dict(id="3", doc_id="b", source_sha256="b"*64),
                dict(id="4", doc_id="gone", source_sha256="d"*64)]
        result = audit(sources, rows)
        self.assertFalse(result["healthy"])
        self.assertEqual(result["totals"], dict(missing=1,surplus=1,stale=1,orphan=1))
        self.assertEqual(result["details"][0]["stale"], ["2"])

    def test_valid_and_invalid_exports(self):
        source = dict(id="a",sha256="a"*64,chunks=1)
        chunk = dict(id="1",doc_id="a",source_sha256="a"*64)
        self.assertTrue(audit([source],[chunk])["healthy"])
        self.assertTrue(audit([],[])["healthy"])
        with self.assertRaises(ValueError):
            audit([source],[chunk,chunk])
        with self.assertRaises(ValueError):
            audit([dict(source,chunks=True)],[])
        with self.assertRaises(ValueError):
            audit([dict(source,sha256="bad")],[])

    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            source,index = Path(folder)/"sources.jsonl",Path(folder)/"index.jsonl"
            source.write_text(json.dumps(dict(id="a",sha256="a"*64,chunks=1))+"\n")
            index.write_text("")
            completed = subprocess.run([sys.executable,str(Path(__file__).with_name("index_sync_audit.py")),
                                        str(source),str(index)],capture_output=True,text=True)
            self.assertEqual(completed.returncode,1,completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["totals"]["missing"],1)
