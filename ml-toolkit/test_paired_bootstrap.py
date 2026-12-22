import unittest
from paired_bootstrap import estimate


class BootstrapTest(unittest.TestCase):
    def test_constant_deltas_and_seed(self):
        rows=[dict(id=str(i),baseline=str(i),candidate=str(i+1)) for i in range(6)]
        r=estimate(rows, 100, 42)
        self.assertEqual((r["mean_delta"],r["lower_95"],r["upper_95"]),(1,1,1))
        self.assertEqual(r,estimate(rows,100,42))

    def test_pairs_not_independent_arms(self):
        rows=[dict(id="a",baseline="0",candidate="1"),dict(id="b",baseline="1",candidate="0")]
        r=estimate(rows,1000,42)
        self.assertEqual(r["mean_delta"],0)
        self.assertLess(r["lower_95"],0)
        self.assertGreater(r["upper_95"],0)
