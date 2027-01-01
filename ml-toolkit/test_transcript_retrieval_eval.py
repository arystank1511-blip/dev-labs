import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from transcript_retrieval_eval import evaluate


SEGMENTS=[dict(id="a",media_id="ru",start_ms=0,end_ms=1000,
               reference="таймер пять минут",hypothesis="таймер десять минут"),
          dict(id="b",media_id="ru",start_ms=1000,end_ms=2000,
               reference="запись результат",hypothesis="запись результат")]
QUERY=dict(id="q",language="ru",text="таймер",relevant=["a","b"],
           facts=[dict(id="duration",sources=["a"],accepted=["пять минут"],forbidden=["десять минут"]),
                  dict(id="record",sources=["b"],accepted=["результат"],forbidden=[])])


class SearchEvalTests(unittest.TestCase):
    def test_location_not_fact_and_window_recovery(self):
        single=evaluate(SEGMENTS,[QUERY],k=1,size=1)
        a,b=(single["captures"][key]["details"][0] for key in ("reference","hypothesis"))
        self.assertTrue(a["location_hit"] and b["location_hit"])
        self.assertEqual(a["facts"][1]["attribution"],"retrieval_missed_fact")
        self.assertEqual(b["facts"][0]["attribution"],"capture_fact_unavailable")
        wide=evaluate(SEGMENTS,[QUERY],k=1,size=2)
        self.assertTrue(wide["captures"]["reference"]["details"][0]["complete_facts"])
        self.assertTrue(wide["transitions"][0]["complete_facts_lost"])

    def test_empty_hypothesis_and_bad_reference(self):
        r=evaluate([dict(s,hypothesis="") for s in SEGMENTS],[QUERY])
        self.assertEqual(r["captures"]["hypothesis"]["windows"],0)
        self.assertTrue(r["transitions"][0]["location_lost"])
        with self.assertRaises(ValueError):evaluate([dict(SEGMENTS[0],reference="wrong"),SEGMENTS[1]],[QUERY])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"segments",Path(tmp)/"queries"
            p.write_text("".join(json.dumps(r)+"\n" for r in SEGMENTS));q.write_text(json.dumps(QUERY)+"\n")
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("transcript_retrieval_eval.py")),
                              str(p),str(q),"--size","2","--k","1"],capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertEqual(json.loads(x.stdout)["captures"]["hypothesis"]["summary"]["location_hits"],1)
