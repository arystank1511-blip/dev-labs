import unittest
from ranking_join import join


class RankingJoinTest(unittest.TestCase):
    def test_alignment_not_row_order(self):
        a=[dict(id="b",gold=["x"]),dict(id="a",gold=["y"])]
        b=[dict(id="a",ranked=["y"],scores=[1]),dict(id="b",ranked=[])]
        self.assertEqual(join(a,b),[dict(id="a",gold=["y"],ranked=["y"]),
                                    dict(id="b",gold=["x"],ranked=[])])
    def test_absent_not_empty(self):
        with self.assertRaisesRegex(ValueError,"missing rankings"):
            join([dict(id="a",gold=["x"]),dict(id="b",gold=["x"])],[dict(id="b",ranked=[])])
