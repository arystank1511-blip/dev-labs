import unittest
from e5_local_encoder import prepare,pool


class E5EncoderTest(unittest.TestCase):
    def test_non_english_prefixes_and_unique_ids(self):
        rows=[dict(id="q",text="Қазақ тіл")]
        self.assertEqual(prepare(rows,"query"),[("q","query: Қазақ тіл")])
        self.assertEqual(prepare(rows,"passage"),[("q","passage: Қазақ тіл")])
        with self.assertRaises(ValueError):prepare(rows*2,"query")

    def test_masked_mean_and_normalization(self):
        result=pool([[3,0],[0,4],[1000,1000]],[1,1,0])
        self.assertAlmostEqual(result[0],.6)
        self.assertAlmostEqual(result[1],.8)
        for hidden,mask in (([[1,0]],[0]),([[0,0]],[1]),([[1,1],[1]],[1,0])):
            with self.assertRaises(ValueError):pool(hidden,mask)
