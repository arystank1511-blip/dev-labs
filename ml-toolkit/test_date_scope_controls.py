import unittest
from pathlib import Path

from bm25_search import read
from scoped_facts import resolve

FIXTURE = Path(__file__).parent / "fixtures/date-scope"


class PublicDateEvidenceControlTest(unittest.TestCase):
    def test_paraphrase_registry_and_manual_controls(self):
        evidence = read(FIXTURE / "evidence.jsonl")
        corpus = read(FIXTURE / "corpus.jsonl")
        self.assertEqual({d["id"] for d in corpus}, {d["id"] for d in evidence})
        cases = read(FIXTURE / "controls.jsonl")
        rows = resolve(evidence, cases)
        for case, row in zip(cases, rows):
            with self.subTest(case=case["id"]):
                self.assertEqual(row["decision"], case["expected_decision"])
                self.assertEqual(row["value"], case["expected"])
