import unittest
from context_budget import pack


class BudgetTest(unittest.TestCase):
    def test_skips_large_counts_unicode_and_separator(self):
        docs=[dict(id="a",text="too long"),dict(id="b",text="🧪"),dict(id="c",text="Қ")]
        r=pack(docs,[dict(id="q",ranked=["a","b","c"])],4)[0]
        self.assertEqual(r["included"],["b","c"])
        self.assertEqual(r["skipped"],["a"])
        self.assertEqual(r["used_chars"],len(r["context"]))
        self.assertEqual(r["context"],"🧪\n\nҚ")
        self.assertEqual(pack(docs,[dict(id="q",ranked=[])],1)[0]["used_chars"],0)

    def test_unknown_and_duplicate(self):
        with self.assertRaises(ValueError):pack([dict(id="a",text="x")],[dict(id="q",ranked=["a","?"])],1)
