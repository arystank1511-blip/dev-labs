import unittest
from selective_risk import evaluate


class SelectiveRiskTest(unittest.TestCase):
    def test_high_score_can_accept_wrong_only(self):
        rows=[dict(score=".9",correct="0"),dict(score=".3",correct="1")]
        lo,hi,none=evaluate(rows,[.3,.9,1])
        self.assertEqual((lo["coverage"],lo["selective_error"]), (1,.5))
        self.assertEqual((hi["coverage"],hi["selective_error"]),(.5,1))
        self.assertIsNone(none["selective_error"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            evaluate([dict(score="inf",correct="0")],[.5])
