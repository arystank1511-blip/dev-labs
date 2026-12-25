import unittest
from query_robustness import report


class QueryRobustnessTest(unittest.TestCase):
    def test_group_worst_and_any(self):
        a=dict(id="a",group="g",gold=["x","y"],ranked=["x","y"])
        b=dict(a,id="b",ranked=["x"])
        c=dict(a,id="c",ranked=[])
        d=dict(a,id="d",group="h",ranked=["y","x"])
        r=report([a,b,c,d],2)
        self.assertEqual((r["all_hit_groups"],r["any_hit_groups"],r["no_hit_groups"]),(1,2,0))
        self.assertEqual(r["macro_min_recall"],.5)
        self.assertEqual(r["details"][0]["missed"],["c"])

    def test_reject_changed_group_gold(self):
        a=dict(id="a",group="g",gold=["x"],ranked=[])
        with self.assertRaises(ValueError):report([a,dict(a,id="b",gold=["y"])],1)
