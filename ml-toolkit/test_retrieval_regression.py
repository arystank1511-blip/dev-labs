import unittest
from retrieval_regression import compare


class RegressionTest(unittest.TestCase):
    def test_same_average_hides_regression(self):
        a=[dict(id="a",gold=["x"],ranked=["x"]),dict(id="b",gold=["y"],ranked=["x"])]
        b=[dict(id="a",gold=["x"],ranked=["y"]),dict(id="b",gold=["y"],ranked=["y"])]
        r=compare(a,b,1)["changes"]["recall"]
        self.assertEqual(r,dict(before=.5,after=.5,improved=["b"],regressed=["a"]))

    def test_gold_must_match(self):
        with self.assertRaises(ValueError):
            compare([dict(id="a",gold=["x"],ranked=["x"])],
                    [dict(id="a",gold=["y"],ranked=["x"])],1)
