import json
from pathlib import Path
import unittest
from retrieval_demo import evaluate,dashboard

ROOT=Path(__file__).parent


class RetrievalDemoTest(unittest.TestCase):
    def test_partial_and_shared_evidence(self):
        rows=[json.loads(line) for line in (ROOT/"fixtures/retrieval-ru-kk.jsonl").read_text().splitlines()]
        r=evaluate(rows)
        self.assertEqual((r["overall"]["hit_at_1"],r["overall"]["hit_at_k"],
                          r["overall"]["all_facts_at_k"],r["overall"]["macro_fact_coverage"]),
                         (.5,.75,.5,.625))
        self.assertEqual(r["by_language"]["kk"]["all_facts_at_k"],.5)
        self.assertEqual(r["by_language"]["ru"]["queries"],2)
        html=dashboard(r)
        self.assertIn("Overall | All facts@3",html)
        self.assertIn("<dd>0.75</dd>",html)

    def test_bad_language_or_duplicate(self):
        row=dict(id="a",language="ru",facts={"date":["a"]},ranked=["a"])
        with self.assertRaises(ValueError):
            evaluate([row,row])
        with self.assertRaises(ValueError):
            evaluate([{**row,"language":"other"}])
