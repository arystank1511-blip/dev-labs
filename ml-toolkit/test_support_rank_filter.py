import unittest
from support_rank_filter import filter_rankings


class RankEligibilityTest(unittest.TestCase):
    def setUp(self):
        self.docs=[dict(id="old",family="sync",platform="desktop",version=2,state="retired"),
                   dict(id="right",family="sync",platform="desktop",version=2,state="active"),
                   dict(id="mobile",family="sync",platform="mobile",version=2,state="active")]
        self.q=[dict(id="q",family="sync",platform="desktop",version=2)]
        self.r=[dict(id="q",ranked=["old","mobile","right"],scores=[.9,.8,.7])]
    def test_filter_before_cutoff(self):
        r=filter_rankings(self.docs,self.q,self.r,1)[0]
        self.assertEqual((r["ranked"],r["scores"],r["eligible_count"]),(["right"],[.7],1))
    def test_unknown_scope_does_not_guess(self):
        self.assertEqual(filter_rankings(self.docs,[dict(self.q[0],version=None)],self.r,1)[0]["ranked"],[])
    def test_malformed_inputs(self):
        for r in ([dict(self.r[0],scores=[.9])],[dict(self.r[0],ranked=["missing"],scores=[.9])]):
            with self.assertRaises(ValueError):filter_rankings(self.docs,self.q,r,1)
