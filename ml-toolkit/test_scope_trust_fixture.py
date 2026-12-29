import unittest
from pathlib import Path
from bm25_search import read


class ScopeTrustFixtureTest(unittest.TestCase):
    def test_matched_cases_and_references(self):
        root=Path(__file__).parent/"fixtures/scope-trust"
        docs,actions,tickets=(read(root/name) for name in ("corpus.jsonl","actions.jsonl","tickets.jsonl"))
        self.assertEqual(len(tickets),24)
        keys={r["id"] for r in actions}
        self.assertEqual({r["action"] for r in docs},keys)
        groups={}
        for row in tickets:
            groups.setdefault(row["case"],[]).append(row)
            self.assertTrue(row["expected_action"] is None or row["expected_action"] in keys)
        for pair in groups.values():
            self.assertEqual({r["language"] for r in pair},{"ru","kk"})
            self.assertEqual(len({(r["expected"],r["expected_action"],tuple(r["expected_fields"])) for r in pair}),1)
