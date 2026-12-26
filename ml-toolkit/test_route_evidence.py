import unittest
from route_evidence import check


class RouteTest(unittest.TestCase):
    def test_reverse_unknown_and_explicit_no(self):
        docs=[dict(id="a",routes=[dict(origin="A",destination="B",operates=True)]),
              dict(id="b",routes=[dict(origin="B",destination="A",operates=False)])]
        q=dict(id="q",origin="B",destination="A",ranked=["a"])
        self.assertEqual(check(docs,[q])[0]["decision"],"unknown")
        self.assertEqual(check(docs,[dict(q,ranked=["a","b"])])[0]["decision"],"not_operating")
        self.assertEqual(check(docs,[dict(q,origin="A",destination="B")])[0]["decision"],"operates")

    def test_conflict_and_unknown_source(self):
        yes=dict(origin="A",destination="B",operates=True)
        docs=[dict(id="x",routes=[yes]),dict(id="y",routes=[dict(yes,operates=False)])]
        row=dict(id="q",origin="A",destination="B",ranked=["x","y"])
        self.assertEqual(check(docs,[row])[0]["decision"],"conflict")
        with self.assertRaises(ValueError):check(docs,[dict(row,ranked=["z"])])
