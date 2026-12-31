import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from segment_interval_alignment import evaluate


def s(id,start,end):return dict(id=id,start_ms=start,end_ms=end)


class SegmentTests(unittest.TestCase):
    def test_matches_one_to_one_and_errors(self):
        row=dict(id="clip",reference=[s("a",0,100),s("b",100,200),s("c",250,300)],
                 predicted=[s("wide",0,200),s("extra",200,210),s("c2",255,295)])
        r=evaluate([row],.5)
        self.assertEqual((r["matched"],r["missed"],r["extra"]),(2,1,1))
        self.assertEqual(r["details"][0]["matches"][-1]["start_error_ms"],5)
        self.assertEqual(r["details"][0]["matches"][-1]["end_error_ms"],-5)

    def test_adjacent_and_invalid(self):
        r=evaluate([dict(id="clip",reference=[s("a",0,5)],predicted=[s("b",5,10)])])
        self.assertEqual(r["matched"],0)
        with self.assertRaises(ValueError):
            evaluate([dict(id="clip",reference=[s("a",0,5),s("b",4,10)],predicted=[])])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"intervals"
            p.write_text(json.dumps(dict(id="clip",reference=[s("a",0,10)],predicted=[s("b",1,9)]))+"\n")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("segment_interval_alignment.py")),
                              str(p),"--iou",".8"],capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertEqual(json.loads(x.stdout)["matched"],1)
