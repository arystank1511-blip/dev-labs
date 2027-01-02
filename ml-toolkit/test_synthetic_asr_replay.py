import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from synthetic_asr_replay import evaluate


PLAN=[dict(id="timer",text="Timer five minutes")]
QUERY=dict(id="q",language="en",text="timer",relevant=["timer"],
           facts=[dict(id="duration",sources=["timer"],accepted=["five minutes"],forbidden=["ten minutes"])])
AUDIO=dict(sha256="a"*64,sample_rate=16000,frames=16000,channels=1,sample_width_bytes=2)


def capture(variant,text):
    return dict(id="timer",variant=variant,language="en",reference=PLAN[0]["text"],hypothesis=text,
                segments=[dict(start_ms=0,end_ms=1100,text=text)],audio=AUDIO,
                noise=None if variant=="clean" else {"requested_snr_db":0})


def report(*rows):return dict(capture_kind="actual_local_asr_on_original_synthetic_tts",captures=list(rows))


class ReplayTests(unittest.TestCase):
    def test_wrong_fact_despite_location_hit(self):
        r=evaluate(PLAN,[QUERY],report(capture("clean","Timer five minutes"),capture("noisy","Timer ten minutes")))
        noisy=r["variants"]["noisy"]
        self.assertEqual(noisy["errors"]["overall"]["word"]["errors"],1)
        summary=noisy["retrieval"]["word"]["captures"]["hypothesis"]["summary"]
        self.assertEqual((summary["location_hits"],summary["complete_facts"]),(1,0))
        self.assertEqual(len(r["timing_flags"]),2)

    def test_missing_or_misaligned(self):
        with self.assertRaises(ValueError):evaluate(PLAN,[QUERY],report(capture("clean","Timer")))
        bad=dict(capture("noisy","Timer"),reference="different")
        with self.assertRaises(ValueError):evaluate(PLAN,[QUERY],report(capture("clean","Timer"),bad))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,q,r=[Path(tmp)/n for n in ("plan","queries","capture")]
            p.write_text(json.dumps(PLAN[0])+"\n")
            q.write_text(json.dumps(QUERY)+"\n")
            r.write_text(json.dumps(report(capture("clean","Timer five minutes"),capture("noisy","Timer ten minutes"))))
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("synthetic_asr_replay.py")),
                              str(p),str(q),str(r)],capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertEqual(json.loads(x.stdout)["cases"],1)
