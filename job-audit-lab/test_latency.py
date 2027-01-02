import unittest
from latency import analyze
T="2027-01-02T08:00:00Z";Q="2027-01-02T08:05:00Z";S="2027-01-02T08:10:00Z";F="2027-01-02T08:10:05Z";O="2027-01-02T08:12:00Z"
def row(**k):return dict(attempt_id="a",slot_id=T,queued_at=Q,started_at=S,finished_at=F,observed_at=O,status="success")|k
class LatencyTest(unittest.TestCase):
    def test_wait_and_execution_not_conflated(self):
        r=analyze([row()],O)["attempts"][0]
        self.assertEqual((r["schedule_to_queue_seconds"],r["queue_to_start_seconds"],r["execution_seconds"],r["queue_to_finish_seconds"],r["finish_to_observation_seconds"]),(300,300,5,305,115))
    def test_queued_age_is_not_a_completed_duration(self):
        r=analyze([row(started_at=None,finished_at=None,observed_at=Q,status="queued")],O)["attempts"][0]
        self.assertIsNone(r["queue_to_start_seconds"]);self.assertIsNone(r["execution_seconds"])
        self.assertEqual(r["open_age_seconds"],420)
    def test_future_observations_excluded(self):
        self.assertEqual(analyze([row()],F)["attempts"],[])
