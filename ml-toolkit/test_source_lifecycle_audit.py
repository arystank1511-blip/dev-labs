import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from source_lifecycle_audit import audit

JAN="2026-01-01T00:00:00Z"
FEB="2026-02-01T00:00:00Z"
MAR="2026-03-01T00:00:00Z"
OLD=dict(id="v1",family="guide",known_at=JAN,valid_from=JAN,valid_until=FEB)
NEW=dict(id="v2",family="guide",known_at=JAN,valid_from=FEB,valid_until=None)


class LifecycleTests(unittest.TestCase):
    def test_boundary_and_publication_time(self):
        sources=[OLD,NEW,dict(NEW,id="late",family="another",known_at=MAR)]
        result=audit(sources,[dict(id="before",as_of=JAN,ranked=["v1","v2"]),
                              dict(id="at",as_of="2026-02-01T05:00:00+05:00",ranked=["v2","v1","late","gone"])])
        self.assertEqual([v["reason"] for v in result["violations"]],
                         ["not_yet_effective","expired","not_yet_known","unknown_document"])
        self.assertTrue(audit([OLD,NEW],[dict(id="q",as_of=FEB,ranked=["v2"])])["healthy"])

    def test_ambiguous_visible_family(self):
        overlap=dict(OLD,valid_until=MAR)
        result=audit([overlap,NEW],[dict(id="q",as_of=FEB,ranked=["v2"])])
        self.assertEqual(result["ambiguous_families"],[dict(id="q",family="guide",visible_ids=["v1","v2"])])
        with self.assertRaises(ValueError):audit([dict(OLD,valid_until=JAN)],[dict(id="q",as_of=JAN,ranked=[])])

    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/name for name in ("docs","queries")]
            for p,rows in zip(paths,([OLD,NEW],[dict(id="q",as_of=FEB,ranked=["v1"])])):
                p.write_text("".join(json.dumps(row)+"\n" for row in rows))
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("source_lifecycle_audit.py")),
                                   *map(str,paths)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads(result.stdout)["violations"][0]["reason"],"expired")
