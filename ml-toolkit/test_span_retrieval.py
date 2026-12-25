import unittest
from span_retrieval import evaluate,iou


class SpanTest(unittest.TestCase):
    def test_touching_and_rank(self):
        self.assertEqual(iou((0,1),(1,2)),0)
        r=evaluate([dict(id="a",gold=[[10,20]],ranked=[[0,10],[12,18],[10,20]]),
                    dict(id="b",gold=[[1,2]],ranked=[])],2,.5)
        self.assertEqual(r["hits"],1)
        self.assertEqual(r["details"][0]["first_hit_rank"],2)
        self.assertAlmostEqual(r["mean_best_iou"],.3)

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            evaluate([dict(id="x",gold=[[0,1]],ranked=[[1,float("inf")]])],1,.5)
