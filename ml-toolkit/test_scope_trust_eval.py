import unittest
from pathlib import Path
from bm25_search import read
from scope_trust_eval import evaluate


class ScopeTrustEvalTest(unittest.TestCase):
    def test_outcomes_and_denominators(self):
        root=Path(__file__).parent/"fixtures/scope-trust"
        args=[read(root/n) for n in ("corpus.jsonl","actions.jsonl","tickets.jsonl")]
        report=evaluate(*args)["methods"]
        for v in report.values():
            self.assertEqual(v["summary"]["cases"],24)
            self.assertEqual(v["by_language"]["ru"]["cases"],12)
            self.assertEqual(v["by_language"]["kk"]["cases"],12)
            self.assertTrue(all(not r["executed"] for r in v["details"]))
        self.assertGreater(report["text_first"]["summary"]["wrong_recommendations"],
                           report["provenance"]["summary"]["wrong_recommendations"])
        self.assertGreater(report["provenance"]["summary"]["needless_questions"],0)
        self.assertGreater(report["provenance"]["summary"]["missed_questions"],0)

    def test_invalid_annotation(self):
        root=Path(__file__).parent/"fixtures/scope-trust"
        c,a,t=[read(root/n) for n in ("corpus.jsonl","actions.jsonl","tickets.jsonl")]
        with self.assertRaises(ValueError): evaluate(c,a,[dict(t[0],expected_fields=["version"])])
