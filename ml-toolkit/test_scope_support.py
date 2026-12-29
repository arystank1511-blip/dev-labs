import unittest
from scope_support import recommend


class ScopeSupportTest(unittest.TestCase):
    def setUp(self):
        self.docs=[dict(id="d",family="export",platform="desktop",version=2,state="active",action="x"),
                   dict(id="m",family="export",platform="mobile",version=2,state="active",action="y")]
        self.actions=[dict(id="x",disposition="explain",description="x"),dict(id="y",disposition="confirm",description="y")]
        self.ticket=dict(id="q",family="export",text="PDF",ranked=["m","d"],
                         observations=[dict(field="version",source="confirmed",value=2),
                                       dict(field="platform",source="observed",value="desktop")])

    def test_correct_scope_filters(self):
        result=recommend(self.docs,self.actions,self.ticket)
        self.assertEqual((result["decision"],result["action"],result["executed"]),("explain","x",False))

    def test_conflict_asks_only_platform(self):
        result=recommend(self.docs,self.actions,dict(self.ticket,text="PDF на телефоне"))
        self.assertEqual((result["decision"],result["question_fields"],result["action"]),("clarify",["platform"],None))

    def test_text_guess_not_enough(self):
        result=recommend(self.docs,self.actions,dict(self.ticket,text="PDF desktop v2",observations=[]))
        self.assertEqual(result["question_fields"],["platform","version"])

    def test_bad_rank_still_rejected(self):
        with self.assertRaises(ValueError):recommend(self.docs,self.actions,dict(self.ticket,ranked=["bad"],observations=[]))
