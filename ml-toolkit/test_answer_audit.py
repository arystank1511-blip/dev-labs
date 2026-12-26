import unittest
from answer_audit import audit


class AnswerAuditTest(unittest.TestCase):
    def test_partial_answer_and_false_citation(self):
        gold=[dict(id="q",facts={"outcome":dict(supports=["a"],contradicts=[]),
               "count":dict(supports=["b"],contradicts=[])},retrieved=["a","c"])]
        correct=dict(id="q",decisions={"outcome":dict(action="affirm",citations=["a"]),
                                      "count":dict(action="abstain",citations=[])})
        self.assertEqual(audit(gold,[correct])["valid_claims"],2)
        bad=dict(id="q",decisions=dict(correct["decisions"],count=dict(action="affirm",citations=["c"])))
        self.assertEqual(audit(gold,[bad])["details"][0]["checks"]["count"]["reason"],"unsupported_or_wrong_assertion")
        bad=dict(id="q",decisions=dict(correct["decisions"],outcome=dict(action="affirm",citations=["c"])))
        self.assertEqual(audit(gold,[bad])["details"][0]["checks"]["outcome"]["reason"],"citation_not_supporting_decision")

    def test_explicit_denial_conflict_and_missing(self):
        gold=[dict(id="q",facts={"a":dict(supports=[],contradicts=["x"]),
                                 "b":dict(supports=["x"],contradicts=["y"])},retrieved=["x","y"])]
        p=[dict(id="q",decisions={"a":dict(action="deny",citations=["x"]),"b":dict(action="abstain",citations=[])})]
        self.assertEqual(audit(gold,p)["fully_valid_queries"],1)
        with self.assertRaises(ValueError):audit(gold,[])
