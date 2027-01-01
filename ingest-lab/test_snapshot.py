import unittest
from contract import Event
from ledger import connect,ingest
from snapshot import snapshot,negative_intervals
T0="2027-01-01T00:00:00Z"
T1="2027-01-01T01:00:00Z"
T2="2027-01-01T02:00:00Z"
def ev(id,delta,stamp=T0):return Event(id,"widget",stamp,delta,"correction")
class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.c=connect(":memory:");self.addCleanup(self.c.close)
    def test_late_receipt_does_not_leak_into_prior_snapshot(self):
        ingest(self.c,"first",T0,[ev("a",-2)])
        ingest(self.c,"late",T2,[ev("b",5)])
        self.assertEqual(snapshot(self.c,T1,T1)["items"][0]["balance"],-2)
        self.assertEqual(snapshot(self.c,T1,T2)["items"][0]["balance"],3)
    def test_future_effective_event_not_visible(self):
        ingest(self.c,"first",T0,[ev("a",3,T2)])
        self.assertEqual(snapshot(self.c,T1,T2)["items"],[])
    def test_same_timestamp_deltas_aggregate_not_arbitrary_order(self):
        ingest(self.c,"first",T0,[ev("a",-2),ev("b",5)])
        self.assertEqual(negative_intervals(self.c,T1,T1),[])
        ingest(self.c,"later",T1,[ev("c",-4,T1)])
        self.assertEqual(negative_intervals(self.c,T2,T2),[{"sku":"widget","effective_at":T1,"balance":-1}])
