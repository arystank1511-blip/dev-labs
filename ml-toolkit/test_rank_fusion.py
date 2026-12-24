import unittest
from rank_fusion import fuse


class FusionTest(unittest.TestCase):
    def test_shared_candidate_wins_without_raw_scores(self):
        a=[dict(id="q",ranked=["a","shared"])]
        b=[dict(id="q",ranked=["b","shared"])]
        self.assertEqual(fuse([a,b],3)[0]["ranked"],["shared","a","b"])
    def test_missing_query_duplicate_doc(self):
        with self.assertRaises(ValueError):
            fuse([[dict(id="q",ranked=[])],[dict(id="z",ranked=[])]],3)
        with self.assertRaises(ValueError):
            fuse([[dict(id="q",ranked=["a","a"])],[dict(id="q",ranked=[])]],3)
