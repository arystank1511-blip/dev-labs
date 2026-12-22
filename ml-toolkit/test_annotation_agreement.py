import unittest
from annotation_agreement import agreement


def rows(a,b):
    return [dict(id=str(i),label_a=x,label_b=y) for i,(x,y) in enumerate(zip(a,b))]


class AgreementTest(unittest.TestCase):
    def test_marginals_and_confusion(self):
        r = agreement(rows("aabb","abab"))
        self.assertEqual((r["raw_agreement"],r["expected_agreement"],r["kappa"]),(.5,.5,0))
        self.assertEqual(r["confusion"],[[1,1],[1,1]])

    def test_degenerate_and_disagreement(self):
        self.assertIsNone(agreement(rows("aa","aa"))["kappa"])
        self.assertEqual(agreement(rows("ab","ba"))["kappa"], -1)
