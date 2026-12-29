import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from slot_capture_audit import audit

ROOT=Path(__file__).resolve().parent


class SlotCaptureAuditTest(unittest.TestCase):
    def test_empty_is_an_actual_success_and_error_is_retained(self):
        trace={"a":{"response":'{"slots": []}',"finish_reason":"stop"},"b":{"error":"bad JSON","finish_reason":"length"}}
        result=audit(["a","b"],trace,{"a":{"predicted":[]}})
        self.assertFalse(result["complete"])
        self.assertEqual(result["failed_cases"],[{"id":"b","finish_reason":"length"}])
        with self.assertRaisesRegex(ValueError,"do not exactly match"):
            audit(["a","b"],trace,{"a":{"predicted":[]},"b":{"predicted":[]}})

    def test_inconsistent_success_and_missing_trace_are_invalid(self):
        for trace in ({"a":{"response":"invalid"}},{"b":{"response":'{"slots":[]}'}}):
            with self.assertRaises(ValueError):
                audit(["a"],trace,{})

    def test_cli_all_failed_is_incomplete_not_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"prompts").write_text(json.dumps({"id":"x","brief":"test"})+"\n")
            (p/"trace.jsonl").write_text(json.dumps({"id":"x","error":"timeout"})+"\n")
            (p/"predictions.jsonl").touch()
            r=subprocess.run([sys.executable,str(ROOT/"slot_capture_audit.py"),str(p/"prompts"),str(p)],
                             text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads(r.stdout)["transport"]["valid"],0)
