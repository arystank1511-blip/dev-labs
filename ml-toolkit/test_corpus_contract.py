import unittest
from corpus_contract import audit


class CorpusContractTest(unittest.TestCase):
    def test_misalignment_unknown_and_duplicate(self):
        d=[dict(id="d",text="original")]
        q=[dict(id="a",text="ҚАЗАҚ  тіл"),dict(id="b",text="қазақ тіл"),dict(id="c",text="test")]
        r=audit(d,q,[dict(id="a",gold=["x"]),dict(id="z",gold=["d"]),dict(id="c",gold=[])])
        self.assertFalse(r["valid"])
        self.assertEqual(r["missing_gold"],["b"])
        self.assertEqual(r["orphan_gold"],["z"])
        self.assertEqual(r["unknown_documents"],{"a":["x"]})
        self.assertEqual(r["duplicate_query_groups"],[["a","b"]])
        self.assertEqual(r["unsupported"],1)

    def test_complete_unsupported_valid(self):
        d=[dict(id="d",text="a")];q=[dict(id="q",text="b")]
        self.assertTrue(audit(d,q,[dict(id="q",gold=[])])["valid"])
        with self.assertRaises(ValueError):audit(d,q,[dict(id="q",gold=["d","d"])])
