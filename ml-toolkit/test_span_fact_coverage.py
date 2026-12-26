import unittest
from span_fact_coverage import evaluate


def s(a,b,d="d"):return dict(doc_id=d,start=a,end=b)


class SpanFactTest(unittest.TestCase):
    def test_adjacent_cover_and_gapped_fail(self):
        gold=[dict(id="q",facts={"a":[s(1,6)],"b":[s(7,10)],"c":[s(3,5,"other")]})]
        ctx=[dict(id="q",fragments=[s(1,4),s(4,6),s(7,8),s(9,10),s(1,9)])]
        # The long overlapping span bridges all gaps to 10.
        self.assertEqual(evaluate(gold,ctx)["details"][0]["covered"],["a","b"])
        ctx[0]["fragments"].pop()
        self.assertEqual(evaluate(gold,ctx)["details"][0]["covered"],["a"])

    def test_alternative_and_id_mismatch(self):
        g=[dict(id="q",facts={"a":[s(1,6),s(0,1,"x")]})]
        self.assertEqual(evaluate(g,[dict(id="q",fragments=[s(0,1,"x")])])["complete_cases"],1)
        with self.assertRaises(ValueError):evaluate(g,[dict(id="z",fragments=[])])
