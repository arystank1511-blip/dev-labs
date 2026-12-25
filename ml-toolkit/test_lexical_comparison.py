import unittest
from pathlib import Path
from bm25_search import read
from lexical_comparison import compare


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).parent/"fixtures"
        self.c=read(root/"lexical/corpus.jsonl")
        self.q=read(root/"lexical-extended/queries.jsonl")
        self.g=read(root/"lexical-extended/gold.jsonl")

    def test_controls_and_unsupported(self):
        r=compare(self.c,self.q,self.g,3)
        self.assertEqual(r["queries"],8)
        self.assertEqual(r["overall"]["word"]["answerable"],6)
        self.assertEqual(r["slices"]["kind"]["exact"]["word"]["hitk"],2)
        self.assertEqual(r["slices"]["kind"]["paraphrase"]["word"]["hitk"],0)
        self.assertEqual(r["slices"]["kind"]["paraphrase"]["char3"]["hitk"],2)
        self.assertEqual(r["overall"]["char3"]["unsupported_with_candidates"],2)
        self.assertIsNone(r["details"][-1]["modes"]["word"]["hitk"])

    def test_consistent_gold_and_kind(self):
        with self.assertRaises(ValueError):compare(self.c,self.q,self.g[:-1])
        bad=[dict(q,kind="exact") if q["kind"]=="unsupported" else q for q in self.q]
        with self.assertRaises(ValueError):compare(self.c,bad,self.g)
