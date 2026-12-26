import unittest
from grounding_dashboard import render


class DashboardTest(unittest.TestCase):
    def test_escaped_claims_and_status_filter(self):
        run=dict(hitk=1,relevance_cases=1,resolved_claims=1,no_relevance_with_candidates=0,no_relevance_cases=1,
                 grounding=dict(claim_counts=dict(supported=1,contradicted=0,conflict=0,unknown=1)))
        item=dict(hitk=True,ranked=["<script>x</script>"],grounding=dict(claims={
            "f":dict(status="supported",support=["x"],contradiction=[]),
            "unknown":dict(status="unknown",support=[],contradiction=[])}))
        report=dict(k=3,runs={"a":run,"b":run},details=[dict(id="<q>",arms={"a":item,"b":item})])
        page=render(report)
        self.assertIn('data-unresolved="true"',page)
        self.assertIn('&lt;script&gt;x&lt;/script&gt;',page)
        self.assertNotIn('<script>x</script>',page)
        self.assertIn('1/2 claims resolved',page)

    def test_arms_must_match(self):
        with self.assertRaises(ValueError):render(dict(runs={},details=[]))
