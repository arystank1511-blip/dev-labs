import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from capture_comparison import compare


def capture(ids, success):
    trace = {key: {"id": key, "response": json.dumps({"prompt": key}), "finish_reason": "stop"} if key in success
             else {"id": key, "error": "invalid", "finish_reason": "length"} for key in ids}
    outputs = {key: {"id": key, "prompt": key} for key in success}
    return trace, outputs


class CaptureComparisonTest(unittest.TestCase):
    def setUp(self):
        self.contracts = {key: {"language": "ru" if i < 2 else "kk"} for i, key in enumerate("abcd")}

    def test_reports_all_four_outcomes_without_dropping_failures(self):
        report = compare(self.contracts, *capture("abcd", "ac"), *capture("abcd", "ab"))
        self.assertFalse(report["review_ready"])
        self.assertEqual(report["complete_pairs"], 1)
        self.assertEqual(report["groups"]["overall"], dict(attempted=4, both_valid=1,
                                                            both_failed=1, left_only=1, right_only=1))
        self.assertEqual(report["groups"]["ru"]["right_only"], 1)
        self.assertEqual(report["groups"]["kk"]["left_only"], 1)
        self.assertEqual(len(report["failed_pairs"]), 3)

    def test_trace_and_output_disagreement_is_invalid(self):
        trace, outputs = capture("abcd", "a")
        outputs["a"]["prompt"] = "not the trace"
        with self.assertRaisesRegex(ValueError, "do not match"):
            compare(self.contracts, trace, outputs, *capture("abcd", "abcd"))

    def test_cli_accepts_all_failed_capture_reports_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            def write(path, rows):
                path.write_text("".join(json.dumps({"id": k, **v})+"\n" for k, v in rows.items()))
            write(base / "contracts", self.contracts)
            for name, success in (("left", ""), ("right", "abcd")):
                folder = base / name
                folder.mkdir()
                tr, out = capture("abcd", success)
                write(folder / "trace.jsonl", tr)
                write(folder / "outputs.jsonl", out)
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("capture_comparison.py")),
                                     str(base / "contracts"), str(base / "left"), str(base / "right")],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["groups"]["overall"]["right_only"], 4)

    def test_missing_trace_id_is_not_failure_assumption(self):
        with self.assertRaisesRegex(ValueError, "exactly one row"):
            compare(self.contracts, *capture("abc", "a"), *capture("abcd", "abcd"))


if __name__ == "__main__":
    unittest.main()
