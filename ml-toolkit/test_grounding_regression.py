import unittest
from grounding_regression import compare


class GroundingRegressionTest(unittest.TestCase):
    def test_equal_relevance_but_sign_flip(self):
        d=[dict(id="a",text="yes"),dict(id="b",text="no")]
        j=[dict(id="q",relevant=["a","b"],facts={"trip":dict(supports=["a"],contradicts=["b"])})]
        a=[dict(id="q",ranked=["a"])]
        b=[dict(id="q",ranked=["b"])]
        r=compare(d,j,a,b,1)
        self.assertEqual((r["reference_hits"],r["candidate_hits"]),(1,1))
        self.assertEqual(r["regressed"],[dict(id="q",claim="trip",before="supported",after="contradicted")])

    def test_unknown_to_resolved_and_conflict(self):
        d=[dict(id="a",text="yes"),dict(id="b",text="no")]
        j=[dict(id="q",relevant=["a","b"],facts={"trip":dict(supports=["a"],contradicts=["b"])})]
        a=[dict(id="q",ranked=[])]
        self.assertEqual(len(compare(d,j,a,[dict(id="q",ranked=["b"])],2)["improved"]),1)
        self.assertEqual(len(compare(d,j,a,[dict(id="q",ranked=["a","b"])],2)["regressed"]),1)
