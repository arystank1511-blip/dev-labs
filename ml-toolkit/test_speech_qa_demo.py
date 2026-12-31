import json
from pathlib import Path
import subprocess
import sys
import unittest
from speech_qa_demo import run

class SpeechQADemoTest(unittest.TestCase):
    def test_counterexample_lower_wer_is_not_fact_preservation(self):
        report=run()
        a,b=(report["variants"][key] for key in ("a","b"))
        self.assertLess(a["errors"]["overall"]["word"]["error_rate"],b["errors"]["overall"]["word"]["error_rate"])
        self.assertEqual(a["critical"]["overall"]["conflicting"],2)
        self.assertEqual(b["critical"]["overall"]["retained"],4)
        self.assertEqual(a["alignment"]["matched"],4)
        self.assertEqual(b["alignment"]["matched"],4)
        self.assertEqual(a["alignment"]["details"][0]["matches"][0]["end_error_ms"],0)
        self.assertEqual(b["alignment"]["details"][0]["matches"][0]["end_error_ms"],-100)
    def test_command_labels_synthetic_capture(self):
        path=Path(__file__).with_name("speech_qa_demo.py")
        r=subprocess.run([sys.executable,str(path)],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(r.stdout)["capture_kind"],"handwritten_fictional_transcripts_not_asr")
