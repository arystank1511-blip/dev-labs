import json
from pathlib import Path
import unittest
from retrieval_cutoffs import sweep,dashboard


class CutoffTest(unittest.TestCase):
    def setUp(self):
        fixture=Path(__file__).parent/"fixtures/retrieval-ru-kk.jsonl"
        self.rows=[json.loads(x) for x in fixture.read_text().splitlines()]

    def test_added_passage_can_complete_fact_without_changing_hit(self):
        r=sweep(self.rows,[1,2,3])
        points=r["points"]
        self.assertEqual([(p["overall"]["any"],p["overall"]["all"]) for p in points],
                         [(2,1),(3,1),(3,2)])
        self.assertEqual([p["overall"]["macro_fact_coverage"] for p in points],[.375,.5,.625])
        self.assertEqual(points[2]["newly_complete"],["ru-1"])
        self.assertIn("3 / 4 cases",dashboard(r))

    def test_exhausted_candidate_lists_and_invalid_cutoffs(self):
        self.assertEqual(len(sweep(self.rows,[4])["points"][0]["shorter_than_k"]),4)
        with self.assertRaises(ValueError):
            sweep(self.rows,[3,1])
