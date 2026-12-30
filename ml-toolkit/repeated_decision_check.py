"""Summarize correctness and repeatability of captured structured decisions.

Gold JSONL id,expected; captures JSONL id,run_id,status (ok/error),decision
(string for ok, null for error). Explicit --runs lists intended run IDs;
missing captures remain distinct from execution errors. Stable wrong answers
are not successes; no stochastic independence or confidence claim is made.
"""
import argparse
import json
from collections import Counter
from bm25_search import read


def ident(v):
    if not isinstance(v,str) or not v.strip():raise ValueError("nonempty string required")
    return v


def evaluate(gold,captures,runs):
    if not isinstance(runs,list) or len(runs)<2 or len(set(map(ident,runs)))!=len(runs):
        raise ValueError("at least two unique run IDs required")
    answers={}
    for row in gold:
        key,answer=ident(row.get("id")),ident(row.get("expected"))
        if key in answers:raise ValueError("duplicate expected case")
        answers[key]=answer
    if not answers:raise ValueError("empty gold")
    seen={}
    for row in captures:
        key,run=ident(row.get("id")),ident(row.get("run_id"))
        status,decision=row.get("status"),row.get("decision")
        if ((key,run) in seen or key not in answers or run not in runs
                or status not in ("ok","error") or "decision" not in row
                or status=="ok" and not isinstance(decision,str)
                or status=="ok" and not decision.strip() or status=="error" and decision is not None):
            raise ValueError("unique planned capture and valid status/decision required")
        seen[(key,run)]=(status,decision)
    details=[]
    for key,expected in sorted(answers.items()):
        values=Counter();errors=[];missing=[]
        for run in runs:
            item=seen.get((key,run))
            if item is None:missing.append(run)
            elif item[0]=="error":errors.append(run)
            else:values[item[1]]+=1
        observed=sum(values.values())
        complete=observed==len(runs)
        stable=complete and len(values)==1
        details.append(dict(id=key,observed=observed,correct=values[expected],errors=errors,missing=missing,
                            stable=stable,always_correct=complete and values[expected]==len(runs),
                            stable_wrong=stable and values[expected]==0,
                            unstable_observed=len(values)>1))
    return dict(cases=len(answers),runs=len(runs),expected_captures=len(answers)*len(runs),
                observed=sum(d["observed"] for d in details),correct=sum(d["correct"] for d in details),
                stable_wrong=sum(d["stable_wrong"] for d in details),
                always_correct=sum(d["always_correct"] for d in details),
                unstable_observed=sum(d["unstable_observed"] for d in details),
                details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gold");p.add_argument("captures");p.add_argument("--runs",nargs="+",required=True)
    a=p.parse_args()
    try:r=evaluate(read(a.gold),read(a.captures),a.runs)
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(r["always_correct"]!=r["cases"])


if __name__=="__main__":raise SystemExit(main())
