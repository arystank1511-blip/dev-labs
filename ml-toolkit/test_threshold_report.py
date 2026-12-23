import unittest
from threshold_report import evaluate


class ThresholdTest(unittest.TestCase):
    def test_tradeoff_and_boundary(self):
        rows = [dict(score=s, label=l) for s, l in [(".9", "1"), (".5", "0"), (".4", "1")]]
        a, b, c = evaluate(rows, [.4, .5, 1])
        self.assertEqual((a["tp"], a["fp"], a["fn"]), (2, 1, 0))
        self.assertEqual((b["tp"], b["fp"], b["fn"]), (1, 1, 1))
        self.assertIsNone(c["precision"])
        self.assertEqual(c["recall"], 0)

    def test_invalid_score(self):
        with self.assertRaises(ValueError):
            evaluate([dict(score="nan", label="1")], [.5])

    def test_cost_tradeoff(self):
        rows=[dict(score=s,label=l) for s,l in [(".9","1"),(".5","0"),(".4","1")]]
        lo,hi=evaluate(rows,[.4,.8],costs=(1,10))
        self.assertEqual((lo["weighted_error_cost"],hi["weighted_error_cost"]),(1,10))
        with self.assertRaises(ValueError):
            evaluate(rows,[.4],costs=(-1,1))
