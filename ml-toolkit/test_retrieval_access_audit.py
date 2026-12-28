import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from retrieval_access_audit import audit


DOCS=[dict(id="public",tenant="a",public=True,groups=[]),
      dict(id="internal",tenant="a",public=False,groups=["team"]),
      dict(id="other",tenant="b",public=True,groups=["team"])]
QUERIES=[dict(id="q",tenant="a",groups=[])]


class AccessAuditTests(unittest.TestCase):
    def test_stages_and_reasons(self):
        result=audit(DOCS,QUERIES,[dict(id="q",stage="retrieve",ranked=["public","internal","other","unknown"]),
                                  dict(id="q",stage="prompt",ranked=["public"])],["retrieve","prompt"])
        self.assertEqual([v["reason"] for v in result["violations"]],
                         ["group_denied","tenant_mismatch","unknown_document"])
        self.assertEqual(result["stages"]["retrieve"],dict(candidates=4,denied=3,affected_queries=1))
        self.assertEqual(result["stages"]["prompt"]["denied"],0)
        self.assertFalse(result["healthy"])

    def test_missing_capture_and_group(self):
        query=dict(QUERIES[0],groups=["team"])
        self.assertTrue(audit(DOCS,[query],[dict(id="q",stage="prompt",ranked=["internal"])],["prompt"])["healthy"])
        missing=audit(DOCS,[query],[],["prompt"])
        self.assertEqual(missing["missing_captures"],[dict(id="q",stage="prompt")])
        with self.assertRaises(ValueError):
            audit(DOCS,[query],[dict(id="q",stage="prompt",ranked=["internal","internal"])],["prompt"])

    def test_cli_missing_is_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/name for name in ("docs","queries","captures")]
            for path,rows in zip(paths,(DOCS,QUERIES,[])):
                path.write_text("".join(json.dumps(row)+"\n" for row in rows))
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("retrieval_access_audit.py")),
                                   *map(str,paths),"--stages","prompt"],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertFalse(json.loads(result.stdout)["healthy"])
