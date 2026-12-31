import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave
from wav_dataset_manifest import inspect


def make(path,rate=16000,channels=1):
    with wave.open(str(path),"wb") as w:
        w.setnchannels(channels);w.setsampwidth(2);w.setframerate(rate);w.writeframes(b"\x00\x00"*rate*channels)


class WavTests(unittest.TestCase):
    def test_metadata_and_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.wav";make(path)
            r=inspect(tmp,["fixture.wav"],16000,1)
            self.assertTrue(r["passed"])
            self.assertEqual(r["details"][0]["duration_seconds"],1)
            self.assertEqual(r["details"][0]["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(inspect(tmp,["fixture.wav"],8000,2)["details"][0]["problems"],["sample_rate","channels"])

    def test_truncation_and_path_restriction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.wav";make(path)
            path.write_bytes(path.read_bytes()[:-100])
            r=inspect(tmp,["fixture.wav","absent.wav"])
            self.assertEqual(r["details"][0]["problems"],["payload_length"])
            self.assertEqual(r["details"][1]["problems"],["missing_file"])
            with self.assertRaises(ValueError):inspect(tmp,["../outside.wav"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.wav";make(path,8000)
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("wav_dataset_manifest.py")),
                              tmp,"fixture.wav","--sample-rate","16000"],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["details"][0]["frames"],8000)
