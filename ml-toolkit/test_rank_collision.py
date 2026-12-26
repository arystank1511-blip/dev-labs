import unittest
from rank_collision import report


class CollisionTest(unittest.TestCase):
    def test_empty_distinct_and_order_collisions(self):
        ranks=[dict(id="a",ranked=["x","y"],scores=[2,1]),dict(id="b",ranked=["x","y"],scores=[2,1]),
               dict(id="c",ranked=[],scores=[]),dict(id="d",ranked=[],scores=[]),
               dict(id="e",ranked=["x","y"],scores=[2,1]),dict(id="f",ranked=["y","x"],scores=[2,1])]
        pairs=[dict(id=str(i),positive=a,negative=b) for i,(a,b) in enumerate([("a","b"),("c","d"),("e","f")])]
        r=report(ranks,pairs,2)
        self.assertEqual(r["nonempty_collisions"],1)
        self.assertEqual(r["both_empty"],1)
        self.assertEqual(r["same_rankings"],2)

    def test_alignment_required(self):
        ranks=[dict(id="a",ranked=["a"],scores=[])]
        with self.assertRaises(ValueError):report(ranks,[],1)
