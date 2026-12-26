import unittest
from pathlib import Path
from bm25_search import read,search
from rank_collision import report
from route_evidence import check
from support_coverage import evaluate


class GroundingFixtureTest(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).parent/"fixtures/grounding-ru-kk"
        self.docs,self.q,self.g,self.pairs,self.routes,self.requests=(
            read(root/name) for name in ("corpus.jsonl","queries.jsonl","judgments.jsonl",
                                      "pairs.jsonl","route-evidence.jsonl","route-requests.jsonl"))

    def test_route_collision_but_structured_decisions_differ(self):
        ranks=search(self.docs,self.q,3,mode="char3")
        self.assertEqual(report(ranks,self.pairs,3)["nonempty_collisions"],2)
        by={r["id"]:r["ranked"] for r in ranks}
        result=check(self.routes,[dict(r,ranked=by[r["id"]]) for r in self.requests])
        self.assertEqual([r["decision"] for r in result],["operates","not_operating","operates","not_operating"])

    def test_partial_evidence_and_manual_oracle_control(self):
        row=next(x for x in self.g if x["id"]=="ru-course")
        partial=evaluate([dict(row,retrieved=["ru-course-outcome","library"])])
        full=evaluate([dict(row,retrieved=["ru-course-outcome","ru-course-count","library"])])
        self.assertEqual(partial["macro_coverage"],.5)
        self.assertEqual(partial["details"][0]["claims"]["six-workshops"]["status"],"unknown")
        self.assertEqual(full["macro_coverage"],1)
        self.assertEqual(full["all_supported"],1)

    def test_family_and_gold_coverage(self):
        self.assertEqual({q["id"] for q in self.q},{r["id"] for r in self.g})
        families={q["id"]:q["family"] for q in self.q}
        self.assertTrue(all(families[p["positive"]]==families[p["negative"]] for p in self.pairs))
