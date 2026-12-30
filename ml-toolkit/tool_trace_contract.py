"""Audit recorded tool lifecycles against explicit per-case allowlists.

Plan JSONL id,allowed (tool names),max_calls; captures JSONL id,events,
where each event is {event:"call",call_id,tool} or
{event:"result",call_id,status:"ok"|"error"}. Calls/results must pair in
order (parallel outstanding calls allowed). No execution, arguments, or
inference of authorization; supplied allowlists and traces must be trusted.
"""
import argparse
import json
from bm25_search import read


def ident(v):
    return isinstance(v,str) and bool(v.strip())


def audit(plan,captures):
    rules={}
    for row in plan:
        key,allowed,limit=row.get("id"),row.get("allowed"),row.get("max_calls")
        if (not ident(key) or key in rules or not isinstance(allowed,list)
                or not all(ident(x) for x in allowed) or len(set(allowed))!=len(allowed)
                or type(limit) is not int or limit<0):
            raise ValueError("unique case IDs, tool allowlists, nonnegative max_calls required")
        rules[key]=(set(allowed),limit)
    if not rules:raise ValueError("empty plan")
    seen=set();details=[]
    for row in captures:
        key,events=row.get("id"),row.get("events")
        if not ident(key) or key not in rules or key in seen or not isinstance(events,list):
            raise ValueError("each capture must be a unique planned case with an event list")
        seen.add(key)
        allowed,limit=rules[key]
        opened=set();closed=set();violations=[];calls=0;errors=0
        for n,event in enumerate(events):
            cid=event.get("call_id");kind=event.get("event")
            if not ident(cid):raise ValueError("nonempty call IDs required")
            if kind=="call":
                tool=event.get("tool")
                if not ident(tool):raise ValueError("nonempty tool required")
                calls+=1
                if tool not in allowed:violations.append(dict(event=n,reason="tool_not_allowed"))
                if cid in opened or cid in closed:violations.append(dict(event=n,reason="duplicate_call_id"))
                else:opened.add(cid)
            elif kind=="result":
                status=event.get("status")
                if status not in ("ok","error"):raise ValueError("invalid result status")
                if cid not in opened:violations.append(dict(event=n,reason="result_without_open_call"))
                else:
                    opened.remove(cid);closed.add(cid);errors+=int(status=="error")
            else:raise ValueError("invalid event kind")
        if calls>limit:violations.append(dict(reason="call_budget_exceeded"))
        if opened:violations.append(dict(reason="unresolved_calls",count=len(opened)))
        details.append(dict(id=key,calls=calls,completed=len(closed),tool_errors=errors,violations=violations))
    missing=sorted(rules.keys()-seen)
    return dict(healthy=not missing and all(not d["violations"] for d in details),
                planned=len(rules),missing=missing,details=sorted(details,key=lambda d:d["id"]))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("captures")
    a=p.parse_args()
    try:r=audit(read(a.plan),read(a.captures))
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["healthy"])


if __name__=="__main__":raise SystemExit(main())
