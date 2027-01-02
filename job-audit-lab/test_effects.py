import unittest
from effects import audit_effects
T="2027-01-02T08:00:00Z";U="2027-01-02T09:00:00Z"
def attempt(key):return dict(attempt_id=key,slot_id=T,queued_at=T,started_at=T,finished_at=T,observed_at=T,status="success")
def receipt(key,attempt_id="a",effect_id="item",status="recorded"):return dict(receipt_id=key,attempt_id=attempt_id,effect_id=effect_id,status=status,occurred_at=T,observed_at=T)
def due(ids):return dict(slot_id=T,effect_ids=ids,observed_at=T)
class EffectsTest(unittest.TestCase):
    def test_unknown_due_differs_from_known_zero(self):
        self.assertIsNone(audit_effects([T],[attempt("a")],[],[],U)["slots"][0]["due_count"])
        self.assertEqual(audit_effects([T],[attempt("a")],[due([])],[],U)["slots"][0]["due_count"],0)
    def test_duplicate_receipts_across_retries_and_missing(self):
        s=audit_effects([T],[attempt("a"),attempt("b")],[due(["item","second"])],
                        [receipt("x"),receipt("y","b"),receipt("z",effect_id="second",status="failed")],U)["slots"][0]
        self.assertEqual(s["duplicate_recorded"],["item"]);self.assertEqual(s["unrecorded_due"],["second"])
        self.assertEqual(s["failed_receipts"],1)
    def test_unlinked_receipt_not_counted(self):
        r=audit_effects([T],[],[due(["item"])],[receipt("x")],U)
        self.assertEqual(r["unlinked_receipts"],["x"]);self.assertEqual(r["slots"][0]["recorded_count"],0)
