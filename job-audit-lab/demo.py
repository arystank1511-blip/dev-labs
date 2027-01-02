"""Replay expected job slots, recorded attempts and effect evidence offline."""
import argparse
import json
from pathlib import Path
from calendar_slots import expected_slots
from coverage import coverage
from effects import audit_effects
from triage import triage
from dashboard import html
from latency import analyze

ROOT=Path(__file__).resolve().parent
def report(data):
    schedule=expected_slots(**data["schedule"])
    cov=coverage(schedule,data["attempts"],data["as_of"],data["grace_seconds"])
    eff=audit_effects([r["slot_id"] for r in schedule["slots"]],data["attempts"],
                      data["due"],data["receipts"],data["as_of"])
    return dict(fixture_kind=data["fixture_kind"],schedule=schedule,coverage=cov,effects=eff,latency=analyze(data['attempts'],data['as_of']),triage=triage(cov,eff))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output");p.add_argument("--fixture",default=str(ROOT/"fixtures/scenario.json"))
    a=p.parse_args();data=json.loads(Path(a.fixture).read_text(encoding="utf-8"))
    if data.get("fixture_kind")!="fictional_job_logs":p.error("fictional fixture required")
    r=report(data);out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
    (out/"report.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"report.html").write_text(html(r),encoding="utf-8")
    print(json.dumps({"status_counts":r["coverage"]["counts"],"issues":len(r["triage"]["issues"]),"action":r["triage"]["action"]},indent=2))
if __name__=="__main__":main()
