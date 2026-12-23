import unittest
from near_duplicate_audit import audit,shingles


class NearDuplicateTest(unittest.TestCase):
    def test_ru_kk_unicode_and_split_boundary(self):
        rows=[dict(id="a",split="train",text="Алма дәмді қызыл жеміс бүгін"),
              dict(id="b",split="test",text="алма дәмді қызыл жеміс ертең"),
              dict(id="c",split="train",text="Алма дәмді қызыл жеміс бүгін")]
        r=audit(rows,.5)
        self.assertEqual(r["candidates"],2)
        self.assertEqual(r["pairs"][0]["jaccard"],.5)
        self.assertNotIn("Алма",str(r))

    def test_short_and_empty(self):
        self.assertEqual(shingles("Сәлем әлем"),{("сәлем","әлем")})
        with self.assertRaises(ValueError):
            shingles("...")
