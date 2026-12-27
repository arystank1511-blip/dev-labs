import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from retry_trace import evaluate


def row(key,n,status,ms,wait=0):
    return dict(request_id=key,attempt=str(n),status=status,elapsed_ms=str(ms),wait_before_ms=str(wait))


class RetryTests(unittest.TestCase):
    def test_recovery_and_tail(self):
        result=evaluate([row("a",2,"ok",30,20),row("b",1,"ok",10),
                         row("a",1,"timeout",100),row("c",1,"error",8)])
        self.assertEqual((result["requests"],result["attempts"],result["recovered"]),(3,4,1))
        self.assertEqual(result["first_attempt_successes"],1)
        self.assertEqual(result["final_failures"],1)
        self.assertEqual(result["success_p95_ms"],150)
        self.assertEqual(result["details"][0]["backoff_ms"],20)

    def test_failure_only_and_invalid_sequence(self):
        self.assertIsNone(evaluate([row("a",1,"error",0)])["success_p95_ms"])
        for rows in ([row("a",2,"ok",1)],[row("a",1,"ok",1),row("a",2,"ok",1)],
                     [row("a",1,"error",1,1)],[row("a",1,"error","nan")],
                     [row("a",1,"error",1),row("a",1,"ok",1)]):
            with self.assertRaises(ValueError):
                evaluate(rows)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"retry.csv"
            path.write_text("request_id,attempt,status,elapsed_ms,wait_before_ms\na,1,error,5,0\na,2,ok,10,5\n")
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("retry_trace.py")),str(path)],
                                  text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["success_p95_ms"],20)
