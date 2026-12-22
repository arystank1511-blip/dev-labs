import unittest
from evidence_coverage import evaluate


class CoverageTest(unittest.TestCase):
    def test_some_vs_all_and_alternatives(self):
        rows=[dict(id="a",facts={"date":["a","alternative"],"place":["b"]},retrieved=["alternative"]),
              dict(id="b",facts={"date":["a"]},retrieved=["a"])]
        r=evaluate(rows)
        self.assertEqual((r["any_fact_rate"],r["all_facts_rate"],r["macro_fact_coverage"]),(1,.5,.75))
        self.assertEqual(r["details"][0]["missing_facts"],["place"])

    def test_empty_retrieval_and_bad_gold(self):
        r=evaluate([dict(id="a",facts={"date":["a"]},retrieved=[])])
        self.assertEqual(r["all_facts_rate"],0)
        with self.assertRaises(ValueError):
            evaluate([dict(id="b",facts={"date":[]},retrieved=[])])
