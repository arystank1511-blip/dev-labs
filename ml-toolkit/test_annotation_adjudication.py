import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from annotation_adjudication import resolve


def review(item,who,g):
    return dict(item_id=item,reviewer=who,grade=g)


PLAN=[dict(item_id=key,reviewers=["r1","r2"]) for key in ("a","b","c","d")]
REVIEWS=[review("a","r1",0),review("a","r2",0),review("b","r1",2),review("b","r2",3),
         review("c","r1",4),review("c","r2",5),review("d","r1",2)]


class AdjudicationTests(unittest.TestCase):
    def test_statuses_and_zero(self):
        r=resolve(PLAN,REVIEWS,[review("b","r3",1)])
        self.assertEqual(r["counts"],dict(agreement=1,adjudicated=1,conflict=1,incomplete=1))
        self.assertEqual([row["grade"] for row in r["details"]],[0,1,None,None])
        self.assertEqual(r["details"][-1]["missing"],["r2"])

    def test_forbidden_overrides(self):
        for row in (review("a","r3",1),review("b","r1",3),review("d","r3",1)):
            with self.assertRaises(ValueError):resolve(PLAN,REVIEWS,[row])
        with self.assertRaises(ValueError):resolve(PLAN,REVIEWS+REVIEWS,[])

    def test_cli_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/name for name in ("plan","reviews","adjudications")]
            for path,rows in zip(paths,(PLAN,REVIEWS,[])):
                path.write_text("".join(json.dumps(row)+"\n" for row in rows))
            r=subprocess.run([sys.executable,str(Path(__file__).with_name("annotation_adjudication.py")),
                              *map(str,paths)],capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads(r.stdout)["counts"]["conflict"],2)
