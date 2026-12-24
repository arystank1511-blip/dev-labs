import unittest
from paired_sign_test import evaluate


class SignTest(unittest.TestCase):
    def test_ties_not_discordant(self):
        rows=[dict(id=str(i),baseline=a,candidate=b) for i,(a,b) in enumerate([("0","1")]*5+[("1","1"),("0","0")])]
        r=evaluate(rows)
        self.assertEqual((r["discordant"],r["both_pass"],r["both_fail"]),(5,1,1))
        self.assertEqual(r["p_two_sided"],.0625)
    def test_all_tied_and_unknown(self):
        self.assertEqual(evaluate([dict(id="x",baseline="0",candidate="0")])["p_two_sided"],1)
        with self.assertRaises(ValueError):evaluate([dict(id="x",baseline="2",candidate="0")])
