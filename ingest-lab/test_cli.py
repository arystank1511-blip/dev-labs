import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
CLI=Path(__file__).with_name("cli.py")
STAMP="2027-01-01T00:00:00Z"
class CLITest(unittest.TestCase):
    def test_ingest_replay_and_readonly_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);db=root/"ledger.db";csv=root/"sample.csv"
            csv.write_text("event_id,sku,effective_at,delta,reason\na,item,"+STAMP+",3,receipt\n")
            def cmd(*args):return subprocess.run([sys.executable,str(CLI),str(db),*args],capture_output=True,text=True)
            add=cmd("ingest",str(csv),"--batch","a","--received-at",STAMP)
            self.assertEqual(add.returncode,0,add.stderr)
            again=cmd("ingest",str(csv),"--batch","a","--received-at",STAMP)
            self.assertTrue(json.loads(again.stdout)["replayed"])
            snap=cmd("snapshot","--effective-through",STAMP,"--known-through",STAMP)
            self.assertEqual(json.loads(snap.stdout)["items"][0]["balance"],3)
            self.assertTrue(json.loads(cmd("audit").stdout)["ok"])
            counts=root/"counts.json";counts.write_text('[{"sku":"item","count":2}]')
            diff=cmd("reconcile",str(counts),"--effective-through",STAMP,"--known-through",STAMP)
            self.assertEqual(diff.returncode,1)
            self.assertEqual(json.loads(diff.stdout)["mismatches"],1)
    def test_malformed_input_and_missing_read_no_database(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);db=root/"ledger.db";csv=root/"bad.csv";csv.write_text("bad")
            for args in [("audit",),("ingest",str(csv),"--batch","x","--received-at",STAMP)]:
                r=subprocess.run([sys.executable,str(CLI),str(db),*args],capture_output=True,text=True)
                self.assertEqual(r.returncode,2);self.assertFalse(db.exists())
