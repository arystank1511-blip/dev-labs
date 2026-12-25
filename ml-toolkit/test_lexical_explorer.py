import unittest
from lexical_explorer import render


class ExplorerTest(unittest.TestCase):
    def setUp(self):
        self.row=dict(id="q",text="<script>alert(1)</script>",language="ru",kind="paraphrase",gold=["doc"],
                      modes=dict(word=dict(ranked=[],scores=[]),char3=dict(ranked=["doc"],scores=[1.2])))

    def test_safe_interactive_rows_and_counts(self):
        u=dict(self.row,id="u",kind="unsupported",gold=[])
        page=render(dict(k=3,details=[self.row,u]))
        self.assertIn('data-outcome="improved"',page)
        self.assertIn('data-outcome="unsupported"',page)
        self.assertIn('role="status"',page)
        self.assertIn('Candidate only',page)
        self.assertIn('1/1',page)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',page)
        self.assertNotIn('<script>alert(1)</script>',page)
        self.assertNotIn('https://',page)

    def test_invalid_scores(self):
        bad=dict(self.row,modes=dict(word=dict(ranked=["a"],scores=[]),char3=dict(ranked=[],scores=[])))
        with self.assertRaises(ValueError):render(dict(k=3,details=[bad]))
