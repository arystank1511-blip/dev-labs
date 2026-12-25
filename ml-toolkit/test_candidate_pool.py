import unittest
from candidate_pool import pool


class PoolTest(unittest.TestCase):
    def test_dedup_blind_and_reproducible(self):
        a=[dict(id="q",ranked=["a","b","c"])];b=[dict(id="q",ranked=["b","d"])]
        q,p=pool([a,b],2,17)
        self.assertEqual({r["document_id"] for r in q},{"a","b","d"})
        self.assertTrue(all(set(r)=={"item_id","query_id","document_id"} for r in q))
        b_id=next(r["item_id"] for r in q if r["document_id"]=="b")
        self.assertEqual(next(r["occurrences"] for r in p if r["item_id"]==b_id),[dict(capture=0,rank=2),dict(capture=1,rank=1)])
        self.assertEqual((q,p),pool([a,b],2,17))

    def test_empty_candidates_and_different_cases(self):
        self.assertEqual(pool([[dict(id="q",ranked=[])],[dict(id="q",ranked=[])]],1,1),([],[]))
        with self.assertRaises(ValueError):
            pool([[dict(id="q",ranked=[])],[dict(id="z",ranked=[])]],1,1)
