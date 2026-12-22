import unittest
from split_audit import audit


class SplitAuditTest(unittest.TestCase):
    def test_normalized_cross_split_leak(self):
        rows = [dict(id="a", split="train", text="  Сәлем  Әлем"),
                dict(id="b", split="test", text="сәлем әлем"),
                dict(id="c", split="train", text="Другой текст")]
        self.assertEqual(audit(rows), {"rows": 3, "cross_split_groups": 1, "affected_rows": 2,
                                      "groups": [{"ids": ["a", "b"], "splits": ["test", "train"]}]})

    def test_same_split_is_not_leak(self):
        self.assertEqual(audit([dict(id=k, split="train", text="один") for k in "ab"])["groups"], [])

    def test_duplicate_id_rejected(self):
        row = dict(id="a", split="test", text="hi")
        with self.assertRaises(ValueError):
            audit([row, row])
