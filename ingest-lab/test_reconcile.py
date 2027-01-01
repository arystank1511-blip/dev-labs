import unittest
from reconcile import reconcile
def base():return dict(effective_through="t1",known_through="t2",
                        items=[dict(sku="a",balance=0),dict(sku="b",balance=3)])
class ReconcileTest(unittest.TestCase):
    def test_explicit_zero_diffends_from_missing(self):
        report=reconcile(base(),[dict(sku="a",count=0),dict(sku="c",count=2)])
        self.assertEqual([r["status"] for r in report["items"]],["match","no_observation","no_ledger"])
        self.assertEqual(report["checked"],1)
        self.assertEqual(report["unknown"],2)
    def test_variance_and_no_mutation(self):
        source=base()
        r=reconcile(source,[dict(sku="b",count=1)])
        self.assertEqual(r["items"][1]["variance"],-2)
        self.assertEqual(source["items"][1]["balance"],3)
    def test_duplicate_and_boolean_rejected(self):
        for rows in [[dict(sku="a",count=True)],[dict(sku="a",count=0)]*2]:
            with self.assertRaises(ValueError):reconcile(base(),rows)
