import unittest
from support_coverage import evaluate


class SupportTest(unittest.TestCase):
    def test_unknown_conflict_negation(self):
        f={"a":{"supports":["x"],"contradicts":[]},"b":{"supports":[],"contradicts":[]},
           "c":{"supports":["x"],"contradicts":["y"]},"d":{"supports":[],"contradicts":["y"]}}
        r=evaluate([dict(id="q",facts=f,retrieved=["x","y","z"])])
        self.assertEqual(r["claim_counts"],dict(supported=1,contradicted=1,conflict=1,unknown=1))
        self.assertEqual(r["macro_coverage"],.25)
        self.assertEqual(r["all_supported"],0)

    def test_single_source_cannot_both_support_and_contradict(self):
        with self.assertRaises(ValueError):
            evaluate([dict(id="q",facts={"a":{"supports":["x"],"contradicts":["x"]}},retrieved=["x"])])
