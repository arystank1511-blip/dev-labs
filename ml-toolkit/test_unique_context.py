import unittest
from unique_context import build


class UniqueContextTest(unittest.TestCase):
    def test_overlap_and_unicode_budget(self):
        d=[dict(id="d",text="Қазақ тілі")]
        c=[dict(id="a",doc_id="d",start=0,end=5,text="Қазақ"),
           dict(id="b",doc_id="d",start=0,end=10,text="Қазақ тілі"),
           dict(id="c",doc_id="d",start=1,end=4,text="аза")]
        r=build(d,c,[dict(id="q",ranked=["a","b","c"])],12)[0]
        self.assertEqual(r["context"],"Қазақ\n\n тілі")
        self.assertEqual(r["used_chars"],len(r["context"]))
        self.assertEqual(r["skipped"],[dict(id="c",reason="already_covered")])
        self.assertEqual(r["fragments"][1]["start"],5)

    def test_rejected_candidate_does_not_consume_coverage(self):
        d=[dict(id="d",text="abcdef")]
        c=[dict(id="a",doc_id="d",start=0,end=6,text="abcdef"),
           dict(id="b",doc_id="d",start=1,end=3,text="bc")]
        r=build(d,c,[dict(id="q",ranked=["a","b"])],2)[0]
        self.assertEqual(r["context"],"bc")
        self.assertEqual(r["skipped"][0]["reason"],"budget")
