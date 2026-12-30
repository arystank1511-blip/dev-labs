import json
import subprocess
import sys
from pathlib import Path
import unittest

ROOT=Path(__file__).parent

class ReplayTest(unittest.TestCase):
    def test_cli_two_cutoffs(self):
        result=subprocess.run([sys.executable,str(ROOT/"replay.py"),str(ROOT/"fixtures/events.jsonl"),str(ROOT/"fixtures/scenario.json")],capture_output=True,text=True,check=True)
        r=json.loads(result.stdout)
        self.assertEqual(r["phases"]["early"]["counts"]["glass-a"]["missing"],1)
        self.assertEqual(r["phases"]["late"]["counts"]["glass-a"]["missing"],0)
        changed=[row for row in r["changed_slots"] if row["early_state"]!=row["late_state"]]
        self.assertEqual(len(changed),1)
        self.assertEqual((changed[0]["early_state"],changed[0]["late_state"]),("missing","ok"))
        self.assertTrue(all("Z" in x["at"] for x in r["phases"]["late"]["slots"]))
