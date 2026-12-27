import unittest
from pathlib import Path

from bm25_search import read, search

FIXTURE = Path(__file__).parent / "fixtures/date-scope"


class DateScopeFixtureTest(unittest.TestCase):
    def test_baseline_rank_inversion_reproducible(self):
        corpus = read(FIXTURE / "corpus.jsonl")
        queries = read(FIXTURE / "queries.jsonl")
        self.assertEqual(len(corpus), 5)
        self.assertEqual(len(queries), 6)
        word = {r["id"]: r["ranked"] for r in search(corpus, queries, 3)}
        char = {r["id"]: r["ranked"] for r in search(corpus, queries, 3, mode="char3")}
        for language in ("ru", "kk"):
            for year in (2026, 2027):
                key = f"{language}-{year}"
                self.assertEqual(word[key][0], key)
                self.assertIn(key, char[key])
            self.assertEqual(char[f"{language}-2026"][0], f"{language}-2027")
        self.assertEqual({r["family"] for r in corpus + queries}, {"ent-january"})
