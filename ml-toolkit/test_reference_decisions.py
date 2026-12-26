import unittest
from reference_decisions import produce
from answer_audit import audit


class ReferenceTest(unittest.TestCase):
    def test_oracle_roundtrip_and_partial(self):
        rows=[dict(id="q",retrieved=["a","b"],facts={
            "outcome":dict(supports=["b"],contradicts=[]),
            "count":dict(supports=["c"],contradicts=[]),
            "reverse":dict(supports=[],contradicts=["a"]),
            "conflict":dict(supports=["a"],contradicts=["b"])})]
        r=produce(rows)
        self.assertEqual([v["action"] for v in r[0]["decisions"].values()],["affirm","abstain","deny","abstain"])
        self.assertEqual(audit(rows,r)["valid_claims"],4)

    def test_empty_grounding_rejected(self):
        with self.assertRaises(ValueError):produce([])
