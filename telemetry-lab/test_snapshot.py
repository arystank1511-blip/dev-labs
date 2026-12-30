import unittest
from record_contract import validate
from test_record_contract import BASE
from snapshot import build

class SnapshotTest(unittest.TestCase):
    def test_replay_not_inflating_count(self):
        rows=[validate(BASE),validate(dict(BASE,received_at="2027-01-01T05:03Z"))]
        result=build(rows,"2027-01-01T05:10Z")
        self.assertEqual((len(result["events"]),result["replays"]),(1,1))
    def test_future_conflict_not_known_early(self):
        rows=[validate(BASE),validate(dict(BASE,value=21,received_at="2027-01-01T05:12Z"))]
        self.assertEqual(len(build(rows,"2027-01-01T05:10Z")["events"]),1)
        later=build(rows,"2027-01-01T05:12Z")
        self.assertEqual((len(later["events"]),len(later["conflicts"])),(0,1))
    def test_fault_conflicts_with_ok(self):
        rows=[validate(BASE),validate(dict(BASE,status="fault",value=None))]
        self.assertEqual(len(build(rows,"2027-01-01T05:10Z")["conflicts"]),1)
