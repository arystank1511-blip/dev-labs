import unittest
from calendar_slots import expected_slots
from coverage import coverage
def r(id,slot,status="success",start=None,end=None,observed=None):
    return dict(attempt_id=id,slot_id=slot,queued_at=slot,started_at=start or slot,finished_at=end or slot,observed_at=observed or end or slot,status=status)
S=expected_slots("2027-01-02","2027-01-02","UTC",["08:00","09:00","10:00","11:00"],[5])
A="2027-01-02T08:00:00Z";B="2027-01-02T09:00:00Z";C="2027-01-02T10:00:00Z"
class CoverageTest(unittest.TestCase):
    def test_missing_pending_future_and_retry(self):
        rows=[r("a",A,status="failure"),r("b",A,start=B,end=B)]
        result=coverage(S,rows,C,60)
        self.assertEqual([x["status"] for x in result["slots"]],["success","missing","pending","future"])
        self.assertEqual(result["slots"][0]["failures"],1)
    def test_late_observed_record_does_not_leak(self):
        rows=[r("b",A,start=B,end=B,observed=C)]
        self.assertEqual(coverage(S,rows,B,60)["slots"][0]["status"],"missing")
        self.assertTrue(coverage(S,rows,C,60)["slots"][0]["late_start"])
    def test_duplicate_success_and_unplanned(self):
        rows=[r("a",A),r("b",A),r("c","2027-01-02T07:00:00Z")]
        x=coverage(S,rows,B,60)
        self.assertEqual(x["slots"][0]["successful_attempts"],2)
        self.assertEqual(x["unplanned_attempts"],["c"])
