import unittest
from pathlib import Path
from bm25_search import read,search
from date_scope_eval import evaluate

FIXTURE=Path(__file__).parent/"fixtures/date-scope"


class DateScopeEvalTest(unittest.TestCase):
    def setUp(self):
        self.c,self.e,self.q=[read(FIXTURE/n) for n in ("corpus.jsonl","evidence.jsonl","queries.jsonl")]

    def test_retrieval_and_resolution_separate(self):
        ranked=search(self.c,self.q,3,mode="char3")
        r=evaluate(self.c,self.e,self.q,ranked)
        self.assertEqual((r["hit1"],r["hitk"],r["resolved_correct"],r["clarified"],r["parser_correct"]),(2,4,4,2,6))
        self.assertEqual(evaluate(self.c,self.e,self.q,ranked,k=1)["resolved_correct"],2)

    def test_incomplete_and_duplicate_ranking_rejected(self):
        ranked=search(self.c,self.q,3)
        for rows in (ranked[:-1],ranked+[ranked[0]], [dict(ranked[0],ranked=["missing"])]+ranked[1:]):
            with self.assertRaises(ValueError):evaluate(self.c,self.e,self.q,rows)
