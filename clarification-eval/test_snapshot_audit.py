import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from session_snapshot import snapshot,write_snapshot,sha
from snapshot_audit import audit

ROOT=Path(__file__).resolve().parent


class SnapshotAuditTest(unittest.TestCase):
    def make(self,path):
        files,_=snapshot({"a":{"id":"a","language":"ru","brief":"Запрос"}},{},{},{})
        write_snapshot(path,files)

    def test_clean_snapshot_and_changed_extra_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"snapshot"
            self.make(p)
            self.assertTrue(audit(p)["valid"])
            (p/"review.html").write_text("changed")
            (p/"summary.json").unlink()
            (p/"extraneous.txt").touch()
            r=audit(p)
            self.assertFalse(r["valid"])
            self.assertEqual(r["changed"],["review.html"])
            self.assertEqual(r["missing"],["summary.json"])
            self.assertEqual(r["extra"],["extraneous.txt"])

    def test_rehashed_but_inconsistent_pack_is_not_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"snapshot";self.make(p)
            payload=b'{"id":"a","brief":"unauthorized"}\n'
            name="retriage/prompts.jsonl"
            (p/name).write_bytes(payload)
            manifest=json.loads((p/"snapshot-manifest.json").read_text())
            manifest["files"][name]={"bytes":len(payload),"sha256":sha(payload)}
            (p/"snapshot-manifest.json").write_text(json.dumps(manifest))
            report=audit(p)
            self.assertFalse(report["valid"])
            self.assertEqual(report["inconsistent"],[name])
            self.assertFalse(report["authentication_verified"])

    def test_cli_rejects_manifest_path_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"snapshot";self.make(p)
            mf=p/"snapshot-manifest.json"
            data=json.loads(mf.read_text());data["files"]["../outside"]={"bytes":0,"sha256":"a"*64}
            mf.write_text(json.dumps(data))
            result=subprocess.run([sys.executable,str(ROOT/"snapshot_audit.py"),str(p)],text=True,capture_output=True)
            self.assertEqual(result.returncode,2,result.stderr)
