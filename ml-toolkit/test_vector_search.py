import unittest
from vector_search import search


class VectorSearchTest(unittest.TestCase):
    def test_ties_negative_and_extreme_scales(self):
        d=[dict(id="b",vector=[1e300,0]),dict(id="a",vector=[1e-300,0]),dict(id="z",vector=[-1.,0])]
        r=search(d,[dict(id="q",vector=[2,0])],3)[0]
        self.assertEqual(r["ranked"],["a","b","z"])
        self.assertEqual(r["scores"],[1,1,-1])

    def test_mismatch_zero_nonfinite_and_bool(self):
        d=[dict(id="d",vector=[1,2])]
        for vector in ([0,0],[1],[float("nan"),1],[True,1]):
            with self.assertRaises(ValueError):search(d,[dict(id="q",vector=vector)],2)
