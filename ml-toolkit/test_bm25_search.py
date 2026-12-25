import unittest
from bm25_search import search,chargrams


class BM25Test(unittest.TestCase):
    def test_kazakh_russian_and_no_match(self):
        corpus=[dict(id="k",text="Мектеп көрмесі қаңтар"),dict(id="r",text="Выставка в январе")]
        queries=[dict(id="a",text="ҚАҢТАР"),dict(id="b",text="выставка"),dict(id="c",text="unseen")]
        v=search(corpus,queries,3)
        self.assertEqual([r["ranked"] for r in v],[["k"],["r"],[]])

    def test_ties_deterministic_and_duplicates(self):
        corpus=[dict(id="b",text="same"),dict(id="a",text="same")]
        self.assertEqual(search(corpus,[dict(id="q",text="same")],2)[0]["ranked"],["a","b"])
        with self.assertRaises(ValueError):
            search(corpus+corpus,[dict(id="q",text="same")],2)

    def test_character_mode_morphology(self):
        corpus=[dict(id="x",text="Выставка рисунков"),dict(id="k",text="Сынама тест өтеді")]
        queries=[dict(id="a",text="выставку"),dict(id="b",text="тестіге")]
        self.assertEqual([r["ranked"] for r in search(corpus,queries,1)],[[],[]])
        self.assertEqual([r["ranked"] for r in search(corpus,queries,1,mode="char3")],[["x"],["k"]])
        self.assertNotIn("а^б",chargrams("а б"))
        self.assertEqual(chargrams("Қ"),["^қ$"])
        with self.assertRaises(ValueError):
            search(corpus,queries,1,mode="bad")
