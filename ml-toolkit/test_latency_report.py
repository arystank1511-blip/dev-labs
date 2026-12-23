import unittest
from latency_report import evaluate,gate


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

    def test_gate_does_not_pass_missing_or_failed_only(self):
        report=evaluate([dict(operation="x",ms="10",status="timeout")])
        limits={k:dict(max_p95_ms=100,max_failure_rate=.1,min_success=1) for k in ("x","y")}
        self.assertEqual([x["reason"] for x in gate(report,limits)],
                         ["insufficient successes","failure rate exceeded","missing operation"])

    def test_gate_at_limits(self):
        report=evaluate([dict(operation="x",ms="10",status="ok")])
        self.assertEqual(gate(report,{"x":dict(max_p95_ms=10,max_failure_rate=0,min_success=1)}),[])
