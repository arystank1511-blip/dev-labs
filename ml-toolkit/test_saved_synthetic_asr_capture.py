import json
from pathlib import Path
import subprocess
import sys
import unittest

from bm25_search import read
from synthetic_asr_replay import evaluate


ROOT=Path(__file__).resolve().parent
PLAN=ROOT/"fixtures/synthetic-asr-en/plan.jsonl"
QUERIES=ROOT/"fixtures/synthetic-asr-en/queries.jsonl"
CAPTURE=ROOT/"results/whisper-synthetic-en-2027-01-02/capture.json"


class SavedASRTests(unittest.TestCase):
    def test_observed_capture_replay(self):
        report=json.loads(CAPTURE.read_text())
        self.assertEqual(len(report["captures"]),12)
        self.assertEqual(report["model_files"]["model.bin"],
                         "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1")
        r=evaluate(read(PLAN),read(QUERIES),report)
        clean,noisy=(r["variants"][v] for v in ("clean","noisy"))
        self.assertEqual((clean["errors"]["overall"]["word"]["errors"],
                          noisy["errors"]["overall"]["word"]["errors"]),(6,38))
        for mode in ("word","char3"):
            ref,hyp=(v["retrieval"][mode]["captures"]["hypothesis"]["summary"] for v in (clean,noisy))
            self.assertEqual((ref["location_hits"],ref["complete_facts"],hyp["location_hits"],hyp["complete_facts"]),(6,5,1,1))
        self.assertEqual(len(r["timing_flags"]),4)

    def test_actual_replay_cli(self):
        x=subprocess.run([sys.executable,str(ROOT/"synthetic_asr_replay.py"),str(PLAN),str(QUERIES),str(CAPTURE)],
                         capture_output=True,text=True)
        self.assertEqual(x.returncode,0,x.stderr)
        self.assertEqual(json.loads(x.stdout)["cases"],6)
