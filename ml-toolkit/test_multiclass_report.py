import unittest
from multiclass_report import evaluate


class MultiClassTest(unittest.TestCase):
    def test_macro_for_missing_and_unpredicted_classes(self):
        r=evaluate([dict(id=str(i),actual=a,predicted=b)
                    for i,(a,b) in enumerate([("a","a"),("a","a"),("b","c")])])
        self.assertEqual(r["accuracy"],2/3)
        self.assertEqual(r["macro_f1"],1/3)
        self.assertIsNone(r["per_class"]["c"]["recall"])
        self.assertIsNone(r["per_class"]["b"]["precision"])

    def test_duplicate_ids(self):
        row=dict(id="a",actual="x",predicted="x")
        with self.assertRaises(ValueError):
            evaluate([row,row])
