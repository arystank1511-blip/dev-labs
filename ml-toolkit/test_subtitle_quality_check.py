import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from subtitle_quality_check import evaluate


def cue(id,a,b,text):return dict(id=id,start_ms=a,end_ms=b,text=text)


class SubtitleTests(unittest.TestCase):
    def test_distinct_flags(self):
        r=evaluate([dict(id="clip",duration_ms=2000,cues=[cue("a",0,1000,"Бір"),
                     cue("b",800,900,"Ұзақ сөз\nмәтін\nүш"),
                     cue("c",1900,2100,"ok")])],10,6,2,300)
        self.assertEqual(r["flagged"],2)
        self.assertEqual(r["details"][0]["cues"][1]["problems"],
                         ["overlap","too_short","too_many_lines","line_too_long","reading_load"])
        self.assertIn("out_of_bounds",r["details"][0]["cues"][2]["problems"])

    def test_exact_boundary_and_invalid(self):
        self.assertTrue(evaluate([dict(id="clip",duration_ms=1000,cues=[cue("a",0,1000,"1 2")])],3,3,1,1000)["passed"])
        with self.assertRaises(ValueError):
            evaluate([dict(id="clip",duration_ms=1000,cues=[cue("a",2,1,"x")])],3,3,1,100)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"cues";p.write_text(json.dumps(dict(id="clip",duration_ms=500,cues=[cue("a",0,500,"12")]))+"\n")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("subtitle_quality_check.py")),
                              str(p),"--max-cps","3","--max-chars","10","--max-lines","2",
                              "--min-duration-ms","100"],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["flagged"],1)
