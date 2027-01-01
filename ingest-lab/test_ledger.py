import tempfile
from pathlib import Path
import unittest
from contract import Event
from ledger import connect,ingest
STAMP="2027-01-01T00:00:00Z"
def event(id="a",delta=4):return Event(id,"widget",STAMP,delta,"receipt")
class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/"ledger.db"
        self.conn=connect(self.path)
        self.addCleanup(self.conn.close)
    def test_batch_replay_and_shared_event(self):
        self.assertEqual(ingest(self.conn,"a",STAMP,[event()])["accepted"],1)
        self.assertTrue(ingest(self.conn,"a",STAMP,[event()])["replayed"])
        self.assertEqual(ingest(self.conn,"b",STAMP,[event(),event("b")])["duplicates"],1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0],2)
    def test_conflict_rolls_back_new_events_and_batch(self):
        ingest(self.conn,"a",STAMP,[event()])
        with self.assertRaisesRegex(ValueError,"conflicting"):
            ingest(self.conn,"b",STAMP,[event("new"),event(delta=5)])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0],1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM batches").fetchone()[0],1)
    def test_duplicate_batch_payload_mismatch_and_reopen(self):
        ingest(self.conn,"batch",STAMP,[event()])
        with self.assertRaisesRegex(ValueError,"batch ID"):
            ingest(self.conn,"batch",STAMP,[event("new")])
        reopened=connect(self.path)
        try:self.assertTrue(ingest(reopened,"batch",STAMP,[event()])["replayed"])
        finally:reopened.close()

    def test_receipt_order_cannot_be_backdated(self):
        later="2027-01-01T02:00:00Z"
        ingest(self.conn,"a",later,[event()])
        with self.assertRaisesRegex(ValueError,"receipt time"):
            ingest(self.conn,"b",STAMP,[event("b")])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM batches").fetchone()[0],1)
