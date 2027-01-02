import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

from speech_noise_control import perturb


def wav(path,values,channels=1):
    with wave.open(str(path),"wb") as f:
        f.setnchannels(channels);f.setsampwidth(2);f.setframerate(16000)
        f.writeframes(struct.pack(f"<{len(values)}h",*values))


class NoiseTests(unittest.TestCase):
    def test_deterministic_and_snr(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,a,b=[Path(tmp)/f"{name}.wav" for name in ("source","a","b")]
            wav(p,[1000,-1000]*1000)
            x=perturb(p,a,10,42);y=perturb(p,b,10,42)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            self.assertEqual(x,y)
            self.assertAlmostEqual(x["measured_snr_db"],10,places=2)
            self.assertEqual(x["frames"],2000)
            with self.assertRaises(FileExistsError):perturb(p,a,10,42)

    def test_silent_and_channels(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,a=[Path(tmp)/f"{name}.wav" for name in ("source","a")]
            wav(p,[0]*4)
            with self.assertRaises(ValueError):perturb(p,a,0,42)
            wav(p,[1,-1]*4,2)
            with self.assertRaises(ValueError):perturb(p,a,0,42)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,a=[Path(tmp)/f"{name}.wav" for name in ("source","a")]
            wav(p,[200,-200]*100)
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("speech_noise_control.py")),
                              str(p),str(a),"--snr-db","5","--seed","9"],capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertEqual(json.loads(x.stdout)["frames"],200)
