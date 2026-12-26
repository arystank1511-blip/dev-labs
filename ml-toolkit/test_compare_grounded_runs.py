import unittest
from compare_grounded_runs import compare


class CompareGroundedTest(unittest.TestCase):
    def test_resolution_distinct_from_positive_support_and_retrieval(self):
        d=[dict(id="x",text="no")]
        j=[dict(id="a",relevant=["x"],facts={"f":dict(supports=["x"],contradicts=[])}),
           dict(id="b",relevant=["x"],facts={"f":dict(supports=[],contradicts=["x"])})]
        x=[dict(id=n,ranked=["x"],scores=[1]) for n in ("a","b")]
        y=[dict(id=n,ranked=[],scores=[]) for n in ("a","b")]
        r=compare(d,j,{"word":x,"other":y},1,[dict(id="pair",positive="a",negative="b")])
        self.assertEqual(r["runs"]["word"]["grounding"]["all_supported"],1)
        self.assertEqual(r["runs"]["word"]["resolved_claims"],2)
        self.assertEqual(r["runs"]["word"]["contrastive"]["nonempty_collisions"],1)
        self.assertEqual(r["runs"]["other"]["fully_resolved_cases"],0)
        self.assertEqual(r["details"][1]["arms"]["word"]["grounding"]["claims"]["f"]["status"],"contradicted")

    def test_single_arm_invalid(self):
        with self.assertRaises(ValueError):compare([],[],{"word":[]},1)

    def test_saved_capture_manifest_and_reproduction(self):
        from pathlib import Path
        import json
        import hashlib
        from bm25_search import read,search
        from rank_fusion import fuse
        root=Path(__file__).parent
        capture=root/"results/e5-2026-12-26"
        manifest=json.loads((capture/"manifest.json").read_text())
        for path,sha in manifest["files"].items():
            self.assertEqual(hashlib.sha256((root/path).read_bytes()).hexdigest(),sha)
        fixture=root/"fixtures/grounding-ru-kk"
        d,q,j,p=[read(fixture/name) for name in ("corpus.jsonl","queries.jsonl","judgments.jsonl","pairs.jsonl")]
        a=search(d,q,3)
        b=search(d,q,3,mode="char3")
        e=read(capture/"ground-dense.jsonl")
        r=compare(d,j,{"word":a,"char3":b,"e5":e,"rrf":fuse([b,e],3)},3,p)
        self.assertEqual([r["runs"][n]["hitk"] for n in ("word","char3","e5","rrf")],[4,6,6,6])
        self.assertEqual([r["runs"][n]["resolved_claims"] for n in ("word","char3","e5","rrf")],[4,8,8,8])
        self.assertEqual(r["runs"]["e5"]["contrastive"]["same_rankings"],2)
        self.assertEqual(r["runs"]["e5"]["contrastive"]["nonempty_collisions"],0)
