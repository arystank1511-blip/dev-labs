import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from capture_matrix import audit


PLAN=[dict(id="a",config="word"),dict(id="b",config="word"),dict(id="a",config="dense"),
      dict(id="b",config="dense")]


class CaptureTests(unittest.TestCase):
    def test_missing_error_skipped_and_unexpected(self):
        rows=[dict(PLAN[0],status="ok"),dict(PLAN[1],status="error"),dict(PLAN[2],status="skipped"),
              dict(id="other",config="word",status="ok")]
        r=audit(PLAN,rows)
        self.assertEqual(r["configs"]["dense"],dict(planned=2,ok=0,error=0,skipped=1,missing=1))
        self.assertEqual(r["unexpected"],[dict(config="word",id="other",status="ok")])
        self.assertFalse(r["complete"])
        self.assertTrue(audit(PLAN,[dict(row,status="ok") for row in PLAN])["complete"])

    def test_duplicate_and_bad_status(self):
        with self.assertRaises(ValueError):audit(PLAN+PLAN,[])
        with self.assertRaises(ValueError):audit(PLAN,[dict(PLAN[0],status="pass")])

    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"plan",Path(tmp)/"results"
            p.write_text("".join(json.dumps(row)+"\n" for row in PLAN));q.write_text("")
            r=subprocess.run([sys.executable,str(Path(__file__).with_name("capture_matrix.py")),
                              str(p),str(q)],capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(len(json.loads(r.stdout)["problems"]),4)
