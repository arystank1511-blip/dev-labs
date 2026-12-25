import unittest
from answerability_report import report


class AnswerabilityTest(unittest.TestCase):
    def test_rates_and_empty_denominator(self):
        rows=[dict(id="1",language="ru",answerable=True,answered=False),
              dict(id="2",language="ru",answerable=False,answered=True),
              dict(id="3",language="kk",answerable=True,answered=True)]
        r=report(rows)
        self.assertEqual(r["overall"]["supported_answer_rate"],.5)
        self.assertEqual(r["overall"]["unsupported_answer_rate"],1)
        self.assertIsNone(r["by_language"]["kk"]["unsupported_answer_rate"])
        self.assertEqual(r["overall"]["unsupported_abstained"],0)

    def test_invalid_booleans_and_duplicates(self):
        row=dict(id="a",answerable=True,answered=False)
        for rows in ([row,row],[dict(row,answered=1)],[]):
            with self.assertRaises(ValueError):report(rows)
