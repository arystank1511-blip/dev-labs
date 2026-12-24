import unittest
from stratified_split import assign


class StratifiedTest(unittest.TestCase):
    def test_reordered_and_rare_label(self):
        rows=[dict(id=str(i),label="rare" if i<2 else "common") for i in range(12)]
        r=assign(rows,.2,7)
        self.assertEqual(r,assign(reversed(rows),.2,7))
        self.assertEqual(r["by_label"],{"common":{"train":8,"test":2},"rare":{"train":1,"test":1}})
    def test_singleton_rejected(self):
        with self.assertRaises(ValueError):assign([dict(id="x",label="a")],.2,7)
