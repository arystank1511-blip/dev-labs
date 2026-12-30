import json
import unittest
from pathlib import Path
from record_contract import read
from snapshot import build
from cadence import classify,summarize
from anomaly import score
from incidents import group

ROOT=Path(__file__).parent/"fixtures"

class ScenarioFixtureTest(unittest.TestCase):
    def test_delayed_event_changes_only_later_snapshot(self):
        meta=json.loads((ROOT/"scenario.json").read_text());data=read(ROOT/"events.jsonl")
        reports=[]
        for phase in ("early","late"):
            snap=build(data,meta[phase])
            report=classify(snap,meta["sensors"],meta["start"],meta["end"],meta["step_minutes"])
            reports.append((snap,report,summarize(report),group(score(report["slots"]),10)))
        a,b=reports
        self.assertEqual((a[0]["not_yet_received"],b[0]["not_yet_received"]),(1,0))
        self.assertEqual(a[2]["glass-a"]["missing"],1);self.assertEqual(b[2]["glass-a"]["missing"],0)
        self.assertEqual(a[2]["glass-b"]["missing"],2)
        self.assertEqual(a[2]["glass-a"]["conflict"],1);self.assertEqual(a[2]["glass-a"]["fault"],1)
        self.assertEqual(a[0]["replays"],1);self.assertEqual(len(a[1]["off_grid"]),1)
        self.assertEqual([(x["kind"],x["slots"]) for x in a[3] if x["sensor"]=="glass-a"],
                         [("deviation",2),("missing",1),("conflict",1),("fault",1)])
