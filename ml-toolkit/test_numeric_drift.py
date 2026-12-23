import unittest
from numeric_drift import compare


def rows(xs):
    return [dict(value=str(x)) for x in xs]


class NumericDriftTest(unittest.TestCase):
    def test_shift_and_equal_proportions(self):
        r=compare(rows([0,2]),rows([1,3]))
        self.assertEqual((r["ks_distance"],r["wasserstein_1"]),(.5,1))
        self.assertEqual(compare(rows([0,2]),rows([0,0,2,2]))["wasserstein_1"],0)

    def test_separated_support(self):
        self.assertEqual(compare(rows([2]),rows([5]))["wasserstein_1"],3)
        with self.assertRaises(ValueError):
            compare(rows([float("nan")]),rows([1]))
