import unittest
from pathlib import Path
from bm25_search import read
from support_policy import decide

FIXTURE=Path(__file__).parent/"fixtures/support-triage"

class PolicyControlTest(unittest.TestCase):
    def test_all_manual_controls(self):
        docs,actions,control=[read(FIXTURE/name) for name in ("corpus.jsonl","actions.jsonl","controls.jsonl")]
        for q,r in zip(control,decide(docs,actions,control)):
            self.assertEqual((r["decision"],r["action"],r["executed"]),(q["expected"],q["action"],False))
