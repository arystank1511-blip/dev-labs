import unittest
from duplicate_groups import group


class GroupTest(unittest.TestCase):
    def test_transitive_and_singleton(self):
        ids=[dict(id=x) for x in "abcd"]
        r=group(ids,[dict(left="b",right="c"),dict(left="a",right="b")])
        self.assertEqual([x["group"] for x in r],["a","a","a","d"])
    def test_unknown(self):
        with self.assertRaises(ValueError):
            group([dict(id="a")],[dict(left="a",right="b")])
