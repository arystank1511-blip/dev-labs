import unittest
from record_contract import validate
from test_record_contract import BASE
from snapshot import build
from cadence import classify,summarize

class CoverageTest(unittest.TestCase):
    def test_half_open_and_pending(self):
        report=classify(build([validate(BASE)],"2027-01-01T05:15Z"),["x"],
                        "2027-01-01T05:00Z","2027-01-01T05:30Z",10)
        self.assertEqual([x["state"] for x in report["slots"]],["ok","pending","pending"])
        self.assertEqual(summarize(report)["x"]["expected_due"],1)
        later=classify(build([validate(BASE)],"2027-01-01T05:20Z"),["x"],
                       "2027-01-01T05:00Z","2027-01-01T05:30Z",10)
        self.assertEqual([x["state"] for x in later["slots"]],["ok","missing","pending"])
    def test_offgrid_and_fault_distinct(self):
        rows=[validate(dict(BASE,status="fault",value=None)),validate(dict(BASE,event_at="2027-01-01T05:01Z"))]
        report=classify(build(rows,"2027-01-01T05:20Z"),["x"],"2027-01-01T05:00Z","2027-01-01T05:20Z",10)
        self.assertEqual([x["state"] for x in report["slots"]],["fault","missing"])
        self.assertEqual(len(report["off_grid"]),1)
    def test_invalid_cadence(self):
        with self.assertRaises(ValueError):classify(build([],"2027-01-01T05:20Z"),["x"],"2027-01-01T05:00Z","2027-01-01T05:21Z",10)
