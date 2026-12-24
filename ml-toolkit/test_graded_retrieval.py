import unittest
from graded_retrieval import evaluate


class GradedTest(unittest.TestCase):
    def test_high_grade_at_top(self):
        grades={"a":3,"b":1}
        perfect=evaluate([dict(id="q",grades=grades,ranked=["a","b"])],2)
        bad=evaluate([dict(id="q",grades=grades,ranked=["b","x","a"])],2)
        self.assertEqual(perfect["macro_ndcg"],1)
        self.assertLess(bad["macro_ndcg"],.2)
        self.assertEqual(bad["details"][0]["unjudged"],["x"])
    def test_unusable_gold(self):
        with self.assertRaises(ValueError):
            evaluate([dict(id="q",grades={"a":0},ranked=["a"])],1)
