import unittest
from pathlib import Path
from bm25_search import read,search
from support_triage_eval import evaluate,metadata_control

F=Path(__file__).parent/"fixtures/support-triage"

class SupportEvalTest(unittest.TestCase):
    def setUp(self):
        self.c,self.q,self.a=[read(F/n) for n in ("corpus.jsonl","queries.jsonl","actions.jsonl")]
        self.r=search(self.c,self.q,len(self.c),mode="char3")

    def test_policy_and_retrieval_have_separate_denominators(self):
        raw=evaluate(self.c,self.q,self.a,self.r)
        filtered=evaluate(self.c,self.q,self.a,self.r,eligible=True)
        self.assertEqual((raw["relevance_cases"],raw["hit1"],raw["hitk"],raw["correct"]),(10,3,6,12))
        self.assertEqual((filtered["hit1"],filtered["hitk"],filtered["cases"],filtered["correct"]),(10,10,16,16))
        self.assertEqual(filtered["by_language"]["ru"]["correct"],8)
        self.assertEqual(filtered["no_relevance_with_candidates"],0)
        self.assertFalse(any(r["executed"] for r in filtered["details"]))

    def test_wrong_metadata_can_recommend_wrong_action(self):
        controls=metadata_control(self.c,self.q,self.a,self.r)
        by={r["field"]:r for r in controls}
        self.assertGreater(by["platform"]["wrong_recommendations"],0)
        self.assertEqual(by["version"]["correct"],0)

    def test_missing_or_duplicate_rankings_fail(self):
        for rows in (self.r[:-1],self.r+[self.r[0]]):
            with self.assertRaises(ValueError):evaluate(self.c,self.q,self.a,rows)
