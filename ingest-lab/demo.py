"""Run fictional CSV ingestion, late-arrival, replay and conflict controls."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
EARLY="2027-01-01T10:00:00Z"
LATE="2027-01-01T11:00:00Z"
EFFECTIVE="2027-01-01T10:00:00Z"

def run(directory):
    out=Path(directory);out.mkdir(parents=True,exist_ok=False)
    db=out/"fictional.db"
    def call(*args,expected=0):
        result=subprocess.run([sys.executable,str(ROOT/"cli.py"),str(db),*args],
                              capture_output=True,text=True)
        if result.returncode!=expected:
            raise RuntimeError(f"unexpected status {result.returncode}: {result.stderr}")
        return json.loads(result.stdout) if result.stdout else {"exit":expected,"message":result.stderr.strip()}
    def load(name,batch,received,expected=0):
        return call("ingest",str(ROOT/"fixtures"/name),"--batch",batch,"--received-at",received,expected=expected)
    def view(command,known,*extra,expected=0):
        return call(command,*extra,"--effective-through",EFFECTIVE,"--known-through",known,expected=expected)
    first=load("initial.csv","first",EARLY)
    early=view("snapshot",EARLY)
    replay=load("initial.csv","first",EARLY)
    late=load("late.csv","late",LATE)
    historical=view("snapshot",EARLY)
    corrected=view("snapshot",LATE)
    conflict=load("conflict.csv","conflict",LATE,2)
    after=view("snapshot",LATE)
    if early!=historical or corrected!=after:
        raise RuntimeError("point-in-time or rollback invariant failed")
    result=dict(fictional_controls_only=True,initial=first,replayed=replay,late=late,
                early=early,after_late=corrected,conflict=conflict,
                historical_unchanged=True,rollback_unchanged=True,
                reconciliation=view("reconcile",LATE,str(ROOT/"fixtures"/"counts.json"),expected=1),
                integrity=call("audit"))
    (out/"report.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output")
    a=p.parse_args();print(json.dumps(run(a.output),indent=2,ensure_ascii=False))
if __name__=="__main__":main()
