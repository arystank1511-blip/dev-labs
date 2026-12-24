import unittest
from slice_metrics import evaluate


class SliceTest(unittest.TestCase):
    def test_pooled_average_hides_slice(self):
        rows=[dict(id=str(i),slice=s,actual=a,predicted=b) for i,(s,a,b) in enumerate([
            ("ru","1","1"),("ru","0","0"),("kk","1","0")])]
        r=evaluate(rows,2)
        self.assertEqual(r["overall"]["accuracy"],2/3)
        self.assertEqual(r["by_slice"]["kk"]["recall"],0)
        self.assertIsNone(r["by_slice"]["kk"]["precision"])
        self.assertTrue(r["by_slice"]["kk"]["low_support"])
    def test_invalid_duplicate(self):
        r=dict(id="a",slice="x",actual="1",predicted="0")
        with self.assertRaises(ValueError):evaluate([r,r])
