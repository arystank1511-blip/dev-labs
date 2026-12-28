import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from stream_latency_report import evaluate


def row(key,status,total,first,tokens):
    return dict(request_id=key,status=status,total_ms=str(total),first_token_ms=str(first),tokens=str(tokens))


class StreamTests(unittest.TestCase):
    def test_partial_and_completed_separate(self):
        result=evaluate([row("a","completed",200,100,11),row("b","cancelled",900,700,2),
                         row("c","timeout",1500,"",0),row("d","error",20,"",0)])
        self.assertEqual(result["first_token_p95_ms"],700)
        self.assertEqual(result["completed_p95_ms"],200)
        self.assertEqual(result["completed_post_first_p50_tokens_per_s"],100)
        self.assertEqual(result["no_token"],2)
        self.assertEqual(result["partial_noncompleted"],1)
        self.assertEqual(result["completion_rate"],.25)

    def test_invalid_and_empty_measurements(self):
        result=evaluate([row("x","completed",1,"",0)])
        self.assertIsNone(result["first_token_p95_ms"])
        self.assertIsNone(result["completed_post_first_p50_tokens_per_s"])
        for bad in (row("x","completed",1,2,1),row("x","cancelled",1,"",1),
                    row("x","error",3,2,0),row("x","timeout","inf","",0)):
            with self.assertRaises(ValueError):evaluate([bad])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"streams.csv"
            path.write_text("request_id,status,total_ms,first_token_ms,tokens\na,timeout,200,,0\n")
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("stream_latency_report.py")),
                                   str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["statuses"]["timeout"],1)
