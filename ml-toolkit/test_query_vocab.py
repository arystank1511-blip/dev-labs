import unittest
from query_vocab import inspect


class QueryVocabTest(unittest.TestCase):
    def test_ru_kk_and_empty_terms(self):
        d=[dict(id="d",text="Қазақ тест")]
        q=[dict(id="a",text="ҚАЗАҚ Қазақ сынама"),dict(id="b",text="неизвестно"),dict(id="c",text="?!")]
        r=inspect(d,q)
        self.assertEqual(r["vocabulary_size"],2)
        self.assertAlmostEqual(r["micro_coverage"],1/3)
        self.assertEqual(r["all_oov_queries"],1)
        self.assertEqual(r["no_term_queries"],1)
        self.assertIsNone(r["details"][2]["coverage"])

    def test_empty_vocab(self):
        with self.assertRaises(ValueError):inspect([dict(id="d",text="?!")],[dict(id="q",text="a")])
