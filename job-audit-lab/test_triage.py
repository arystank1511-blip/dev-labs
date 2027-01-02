import unittest
from triage import triage
def run(**kwargs):return dict(slot_id="x",status="success",late_start=False,successful_attempts=1)|kwargs
def effect(**kwargs):return dict(slot_id="x",due_count=None,unrecorded_due=None,unexpected=None,duplicate_recorded=[])|kwargs
def diagnose(a,b):return triage(dict(slots=[a],unplanned_attempts=[]),dict(slots=[b],unlinked_receipts=[]))["issues"]
class TriageTest(unittest.TestCase):
    def test_success_with_unknown_due_is_not_failure(self):
        self.assertEqual([x["kind"] for x in diagnose(run(),effect())],["due_unknown"])
    def test_pending_slot_not_flagged_for_unknown_due(self):
        self.assertEqual(diagnose(run(status="pending",successful_attempts=0),effect()),[])
    def test_missing_and_known_effect_gap_separate(self):
        result=diagnose(run(status="missing",successful_attempts=0),effect(due_count=1,unrecorded_due=["a"]))
        self.assertEqual([x["kind"] for x in result],["schedule_gap","effect_evidence_gap"])
