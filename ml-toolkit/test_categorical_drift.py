import unittest
from categorical_drift import compare


def rows(values):
    return [dict(category=x) for x in values]


class DriftTest(unittest.TestCase):
    def test_unseen_and_total_variation(self):
        r = compare(rows("aabb"), rows("abcc"))
        self.assertEqual(r["total_variation"], .5)
        self.assertEqual(r["unseen"], ["c"])

    def test_equal_proportions_not_equal_counts(self):
        self.assertEqual(compare(rows("ab"), rows("aabb"))["total_variation"], 0)
        self.assertEqual(compare(rows("aa"), rows("bb"))["total_variation"], 1)
