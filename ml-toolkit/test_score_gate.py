import unittest
from score_gate import calibrate


class ScoreGateTest(unittest.TestCase):
    def test_holdout_not_used_for_threshold_and_ties(self):
        val=[dict(id="a",answerable=True,score=.8),dict(id="b",answerable=False,score=.7)]
        test=[dict(id="c",answerable=True,score=None),dict(id="d",answerable=False,score=.9)]
        r=calibrate(val,test,0)
        self.assertEqual(r["threshold"],.8)
        self.assertEqual(r["validation"]["unsupported_rate"],0)
        self.assertEqual(r["holdout"]["unsupported_rate"],1)
        self.assertEqual(r["holdout"]["supported_rate"],0)
        val[1]["score"]=.8
        self.assertTrue(calibrate(val,test,0)["always_abstain"])

    def test_overlap_and_missing_class(self):
        val=[dict(id="a",answerable=True,score=1),dict(id="b",answerable=False,score=0)]
        with self.assertRaises(ValueError):calibrate(val,val,0)
        with self.assertRaises(ValueError):calibrate(val,val[:1],0)

    def test_family_leakage_and_missing_metadata(self):
        val=[dict(id="a",answerable=True,score=1,family="route-a"),
             dict(id="b",answerable=False,score=0,family="route-a")]
        test=[dict(id="c",answerable=True,score=1,family="route-b"),
              dict(id="d",answerable=False,score=0,family="route-b")]
        self.assertTrue(calibrate(val,test,0,True)["family_guard"])
        with self.assertRaisesRegex(ValueError,"families overlap"):
            calibrate(val,[dict(r,family="route-a") for r in test],0)
        with self.assertRaisesRegex(ValueError,"family required"):
            calibrate(val,[{k:v for k,v in r.items() if k!="family"} for r in test],0)
