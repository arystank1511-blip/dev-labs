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

    def test_cluster_resampling_preserves_correlated_cases(self):
        rows=[dict(id=str(i),baseline="0",candidate="1" if i<5 else "-1",
                   language_pair="a" if i<5 else "b") for i in range(10)]
        r=estimate(rows,1000,42,"language_pair")
        self.assertEqual((r["clusters"],r["lower_95"],r["upper_95"]),(2,-1,1))
        with self.assertRaises(ValueError):
            estimate(rows[:5],100,42,"language_pair")
