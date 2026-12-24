import unittest
from csv_profile import profile


class ProfileTest(unittest.TestCase):
    def test_counts_only(self):
        r=profile(iter([["a","b"],["private"," "],["private","1"],["new",""]]))
        self.assertEqual(r["columns"]["a"]["distinct_nonmissing"],2)
        self.assertEqual(r["columns"]["b"]["missing_rate"],2/3)
        self.assertNotIn("private",str(r))
    def test_duplicate_ragged_empty(self):
        for rows in ([["a","a"]],[["a","b"],["1"]]):
            with self.assertRaises(ValueError): profile(iter(rows))
        self.assertIsNone(profile(iter([["a"]]))["columns"]["a"]["missing_rate"])
