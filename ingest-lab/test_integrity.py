import tempfile
from pathlib import Path
import unittest
from contract import Event
from ledger import connect,ingest
from integrity import audit,audit_file
STAMP="2027-01-01T00:00:00Z"
class IntegrityTest(unittest.TestCase):
    def test_detect_count_mismatch_and_orphan(self):
        c=connect(":memory:");self.addCleanup(c.close)
        ingest(c,"batch",STAMP,[Event("e","a",STAMP,3,"receipt")])
        self.assertTrue(audit(c)["ok"])
        c.execute("UPDATE batches SET accepted=2")
        self.assertFalse(audit(c)["ok"])
        c.execute("UPDATE batches SET accepted=1")
        c.execute("PRAGMA foreign_keys=OFF")
        c.execute("UPDATE events SET batch_id='missing'")
        self.assertEqual(audit(c)["foreign_key_violations"],1)
    def test_read_only_existing_and_no_missing_file_creation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"ledger.db"
            with self.assertRaises(FileNotFoundError):audit_file(path)
            self.assertFalse(path.exists())
            c=connect(path);c.close()
            self.assertTrue(audit_file(path)["ok"])
