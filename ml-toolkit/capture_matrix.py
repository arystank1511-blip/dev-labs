"""Audit expected benchmark execution coverage before computing quality scores.

Plan JSONL id,config; results JSONL id,config,status (ok,error,skipped).
Missing, skipped and errored jobs remain distinct; unexpected captures
invalidate a plan. Quality metrics are intentionally outside this audit.
Exit 1 unless every planned run returned ok; exit 2 on malformed inputs.
"""
import argparse
from collections import defaultdict
import json
from bm25_search import read


def pair(row):
    key,config=row.get("id"),row.get("config")
    if any(not isinstance(v,str) or not v.strip() for v in (key,config)):
        raise ValueError("nonempty case and config IDs required")
    return config,key


def audit(plan,results):
    expected=set()
    for row in plan:
        key=pair(row)
        if key in expected:raise ValueError("duplicate planned execution")
        expected.add(key)
    if not expected:raise ValueError("empty plan")
    actual={}
    for row in results:
        key=pair(row);status=row.get("status")
        if key in actual or status not in ("ok","error","skipped"):
            raise ValueError("duplicate execution or invalid status")
        actual[key]=status
    by_config=defaultdict(lambda:dict(planned=0,ok=0,error=0,skipped=0,missing=0))
    problems=[]
    for config,key in sorted(expected):
        status=actual.get((config,key),"missing")
        by_config[config]["planned"]+=1
        by_config[config][status]+=1
        if status!="ok":problems.append(dict(config=config,id=key,status=status))
    extra=[dict(config=config,id=key,status=actual[(config,key)]) for config,key in sorted(actual.keys()-expected)]
    return dict(complete=not problems and not extra,planned=len(expected),
                configs=dict(by_config),problems=problems,unexpected=extra)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan");p.add_argument("results");a=p.parse_args()
    try:r=audit(read(a.plan),read(a.results))
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))
    return int(not r["complete"])


if __name__=="__main__":raise SystemExit(main())
