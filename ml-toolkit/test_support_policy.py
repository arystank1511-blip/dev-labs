import unittest
from support_policy import decide


class SupportPolicyTest(unittest.TestCase):
    def setUp(self):
        self.actions=[dict(id="look",disposition="explain",description="Inspect status"),
                      dict(id="change",disposition="confirm",description="Change setting")]
        self.docs=[dict(id="old",family="sync",platform="desktop",version=2,state="retired",action="change"),
                   dict(id="new",family="sync",platform="desktop",version=2,state="active",action="look"),
                   dict(id="mobile",family="sync",platform="mobile",version=2,state="active",action="change")]
    def req(self,**kwargs):
        return dict(dict(id="q",family="sync",platform="desktop",version=2,ranked=["old","mobile","new"]),**kwargs)

    def test_only_active_scoped_evidence(self):
        r=decide(self.docs,self.actions,[self.req()])[0]
        self.assertEqual((r["decision"],r["action"],r["executed"]),("explain","look",False))
        self.assertEqual(r["excluded"],{"old":["retired"],"mobile":["wrong_platform"]})

    def test_missing_scope_and_wrong_version(self):
        for req in (self.req(version=None),self.req(platform=None)):
            self.assertEqual(decide(self.docs,self.actions,[req])[0]["decision"],"clarify")
        self.assertEqual(decide(self.docs,self.actions,[self.req(version=1)])[0]["decision"],"unknown")
        self.assertEqual(decide(self.docs,self.actions,[self.req(ranked=["old"])])[0]["decision"],"unknown")

    def test_confirmation_and_conflict_never_execute(self):
        r=decide(self.docs,self.actions,[self.req(platform="mobile")])[0]
        self.assertEqual((r["decision"],r["executed"]),("confirm",False))
        conflicting=dict(self.docs[1],id="conflict",action="change")
        r=decide(self.docs+[conflicting],self.actions,[self.req(ranked=["new","conflict"])])[0]
        self.assertEqual((r["decision"],r["action"]),("conflict",None))

    def test_bad_catalog_and_rank_fail_closed(self):
        with self.assertRaises(ValueError):decide(self.docs,self.actions,[self.req(ranked=["no-such-id"])])
        with self.assertRaises(ValueError):decide(self.docs,self.actions[:1],[self.req()])
        with self.assertRaises(ValueError):decide(self.docs,self.actions,[self.req(version=True)])
