import unittest
from rank_overlap import compare


class RankOverlapTest(unittest.TestCase):
    def test_order_changes_and_empty(self):
        a=[dict(id="q",ranked=["a","b"]),dict(id="z",ranked=[])]
        b=[dict(id="q",ranked=["b","a"]),dict(id="z",ranked=[])]
        r=compare(a,b,2)
        self.assertEqual(r["both_empty"],1)
        self.assertEqual(r["macro"],dict(top1=0,jaccard=1,prefix_overlap=.5))
        self.assertIsNone(compare(a[1:],b[1:],2)["macro"]["jaccard"])

    def test_one_empty_and_misalignment(self):
        self.assertEqual(compare([dict(id="q",ranked=[])],[dict(id="q",ranked=["x"])],5)["macro"]["jaccard"],0)
        with self.assertRaises(ValueError):
            compare([dict(id="q",ranked=[])],[dict(id="t",ranked=[])],2)
