import unittest
from latency_report import evaluate


class LatencyTest(unittest.TestCase):
    def test_percentile_and_failure_rate_are_separate(self):
        rows = [dict(operation="search", ms=str(ms), status=status)
                for ms, status in [(10, "ok"), (20, "ok"), (500, "timeout"), (30, "error")]]
        r = evaluate(rows)["search"]
        self.assertEqual((r["p50_ms"], r["p95_ms"], r["failure_rate"]), (10, 20, .5))

    def test_all_failed(self):
        r = evaluate([dict(operation="other", ms="3", status="error")])["other"]
        self.assertIsNone(r["p99_ms"])
        self.assertEqual(r["failure_rate"], 1)
