import unittest
from anomaly import score
from test_anomaly import slots
from incidents import group

class IncidentTest(unittest.TestCase):
    def test_merge_adjacent_but_not_different_types(self):
        r=score(slots([20,20,20,30,30,None,None,20]))
        result=group(r,10)
        self.assertEqual([(x["kind"],x["slots"]) for x in result],[("deviation",2),("missing",2)])
        self.assertEqual(result[0]["end_exclusive"],result[1]["start"])
    def test_unknown_not_incident(self):
        self.assertEqual(group(score(slots([20,20])),10),[])
    def test_invalid_order(self):
        r=score(slots([20,20]))
        with self.assertRaises(ValueError):group(r[::-1],10)
