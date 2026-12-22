import unittest
from retrieval_metrics import evaluate


class RetrievalTest(unittest.TestCase):
    def test_hit_not_full_recall(self):
        r = evaluate([dict(id="a", gold=["x", "y"], ranked=["z", "x", "y"]),
                      dict(id="b", gold=["x"], ranked=[])], 2)
        self.assertEqual(r["macro"]["hit"], .5)
        self.assertEqual(r["macro"]["recall"], .25)
        self.assertEqual(r["macro"]["reciprocal_rank"], .25)
        self.assertAlmostEqual(r["details"][0]["ndcg"], .3868528)
        self.assertEqual(r["details"][0]["missing"], ["y"])

    def test_perfect_and_duplicates(self):
        self.assertEqual(evaluate([dict(id="a", gold=["x"], ranked=["x"])], 1)["macro"]["ndcg"], 1)
        with self.assertRaises(ValueError):
            evaluate([dict(id="a", gold=["x"], ranked=["x", "x"])], 2)
