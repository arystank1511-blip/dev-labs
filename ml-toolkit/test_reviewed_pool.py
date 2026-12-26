import unittest
from reviewed_pool import convert


class ReviewedPoolTest(unittest.TestCase):
    def test_explicit_zero_and_positive(self):
        q=[dict(item_id="i1",query_id="q",document_id="a"),
           dict(item_id="i2",query_id="q",document_id="b")]
        self.assertEqual(convert(q,[dict(item_id="i2",grade=0),dict(item_id="i1",grade=2)]),
                         [dict(id="q",grades={"a":2,"b":0})])
        with self.assertRaisesRegex(ValueError,"incomplete"):convert(q,[dict(item_id="i1",grade=2)])

    def test_unknown_and_duplicate_judgment(self):
        q=[dict(item_id="i",query_id="q",document_id="a")]
        for a in ([dict(item_id="x",grade=1)],[dict(item_id="i",grade=1)]*2):
            with self.assertRaises(ValueError):convert(q,a)
