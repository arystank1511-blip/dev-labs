from pathlib import Path
import unittest
from lexical_benchmark import run
from bm25_search import read


class LexicalBenchmarkTest(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).parent/"fixtures/lexical"
        self.corpus,self.queries,self.gold=[read(self.root/name) for name in ("corpus.jsonl","queries.jsonl","gold.jsonl")]

    def test_exact_and_paraphrase_controls(self):
        ranks,report=run(self.corpus,self.queries,self.gold,3)
        self.assertEqual(report["queries"],4)
        self.assertEqual(report["macro"]["hit"],.5)
        hits={r["id"]:r["hit"] for r in report["details"]}
        self.assertEqual(hits,{"kk-exact":1,"ru-exact":1,"kk-paraphrase":0,"ru-paraphrase":0})
        self.assertEqual({r["id"] for r in ranks},set(hits))

    def test_missing_gold_fails(self):
        with self.assertRaisesRegex(ValueError,"unexpected rankings"):
            run(self.corpus,self.queries,self.gold[:-1],3)
