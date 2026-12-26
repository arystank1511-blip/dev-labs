import unittest
from grounded_eval import evaluate


class GroundedEvalTest(unittest.TestCase):
    def test_contradictory_relevance_not_positive_support(self):
        corpus=[dict(id="a",text="No trip")]
        judgments=[dict(id="q",relevant=["a"],facts={"trip":dict(supports=[],contradicts=["a"])}),
                   dict(id="p",relevant=[],facts={"price":dict(supports=[],contradicts=[])})]
        ranks=[dict(id="q",ranked=["a"]),dict(id="p",ranked=["a"])]
        r=evaluate(corpus,judgments,ranks,1)
        self.assertEqual((r["relevance_cases"],r["hit1"],r["hitk"]),(1,1,1))
        self.assertEqual(r["no_relevance_with_candidates"],1)
        self.assertEqual(r["grounding"]["claim_counts"],dict(supported=0,contradicted=1,conflict=0,unknown=1))

    def test_unknown_label_and_missing_ranking(self):
        corpus=[dict(id="a",text="x")]
        j=[dict(id="q",relevant=["a"],facts={"f":dict(supports=["bad"],contradicts=[])})]
        with self.assertRaises(ValueError):evaluate(corpus,j,[dict(id="q",ranked=["a"])],1)
        with self.assertRaises(ValueError):evaluate(corpus,j,[],1)
