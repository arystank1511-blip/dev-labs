import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from timed_transcript_windows import build


def segment(id,media,a,b,text):
    return dict(id=id,media_id=media,start_ms=a,end_ms=b,text=text)


class WindowTests(unittest.TestCase):
    def test_gaps_media_tail_and_silence(self):
        rows=[segment("b","ru",10,20,"екі"),segment("a","ru",0,10,""),
              segment("c","ru",100,110,"far"),segment("d","kk",0,10,"другой"),
              segment("e","kk",10,20,""),segment("f","kk",20,30,"tail")]
        r=build(rows,2,1,20)
        self.assertEqual([x["segment_ids"] for x in r],[["d","e"],["e","f"],["a","b"],["c"]])
        self.assertEqual(r[2]["text"],"екі");self.assertEqual(r[2]["start_ms"],0)
        self.assertEqual(r[3]["start_ms"],100)
        self.assertEqual(build([segment("a","m",0,10,"")]),[])

    def test_validation(self):
        with self.assertRaises(ValueError):
            build([segment("a","m",0,10,"a"),segment("b","m",5,20,"b")])
        with self.assertRaises(ValueError):build([segment("a","m",0,10,"a")],1,2)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"segments";p.write_text(json.dumps(segment("a","m",0,10,"Қазақ"))+"\n")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("timed_transcript_windows.py")),str(p)],
                              capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertEqual(json.loads(x.stdout)["segment_ids"],["a"])
