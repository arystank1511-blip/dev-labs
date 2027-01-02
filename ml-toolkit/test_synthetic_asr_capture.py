from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from synthetic_asr_capture import validate_plan,decode


class CaptureTests(unittest.TestCase):
    def test_plan_bounds(self):
        self.assertEqual(validate_plan([dict(id="case-a",text="Three tasks.")]),[("case-a","Three tasks.")])
        for rows in ([],[dict(id="../a",text="x")],[dict(id="a",text="")],
                     [dict(id="a",text="x")]*2):
            with self.assertRaises(ValueError):validate_plan(rows)

    def test_lazy_decode(self):
        class Mock:
            def transcribe(self,*args,**kwargs):
                self.kwargs=kwargs
                return iter([SimpleNamespace(start=0,end=.5,text=" first "),
                             SimpleNamespace(start=.5,end=1.3,text=" second")]),None
        model=Mock()
        with patch("synthetic_asr_capture.load_audio",return_value=object()):
            r=decode(model,Path("fixture.wav"))
        self.assertEqual(r["hypothesis"],"first second")
        self.assertEqual(r["segments"][1]["end_ms"],1300)
        self.assertEqual(model.kwargs["language"],"en")

    def test_cli_help_without_optional_dependencies(self):
        x=subprocess.run([sys.executable,str(Path(__file__).with_name("synthetic_asr_capture.py")),"--help"],
                         capture_output=True,text=True)
        self.assertEqual(x.returncode,0,x.stderr)
        self.assertIn("--snr-db",x.stdout)
