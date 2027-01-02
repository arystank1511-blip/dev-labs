import unittest
from attempts import validate
T="2027-01-02T08:00:00Z"
U="2027-01-02T08:01:00Z"
V="2027-01-02T08:02:00Z"
def attempt(**kw):return dict(attempt_id="a",slot_id=T,queued_at=T,started_at=U,finished_at=V,observed_at=V,status="success")|kw
class AttemptsTest(unittest.TestCase):
    def test_success_and_cancel_before_start(self):
        self.assertEqual(len(validate([attempt(),attempt(attempt_id="b",started_at=None,status="cancelled")])),2)
    def test_no_future_finish_in_observation(self):
        with self.assertRaises(ValueError):validate([attempt(observed_at=U)])
    def test_duplicate_and_bad_state(self):
        with self.assertRaises(ValueError):validate([attempt(),attempt()])
        with self.assertRaises(ValueError):validate([attempt(status="queued")])
