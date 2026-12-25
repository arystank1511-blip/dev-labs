"""Measure retrieval robustness over explicitly grouped query variants.

JSONL id, group, gold, ranked; all variants of one group must share gold IDs.
Counts groups that hit on every variant, on any variant, and none; reports
minimum group recall instead of letting many variants dominate the score.
"""
import argparse
import json
from retrieval_metrics import evaluate


def report(rows,k):
    rows=list(rows)
    scored=evaluate(rows,k)
    by_id={r["id"]:r for r in scored["details"]}
    groups={}; labels={}
    for r in rows:
        g=r.get("group")
        if not isinstance(g,str) or not g.strip():raise ValueError("nonempty group required")
        label=set(r["gold"])
        if g in labels and label!=labels[g]:raise ValueError("group gold labels differ")
        labels[g]=label
        groups.setdefault(g,[]).append(by_id[r["id"]])
    details=[]
    for g,rs in sorted(groups.items()):
        details.append(dict(group=g,variants=len(rs),any_hit=any(r["hit"] for r in rs),
                            all_hit=all(r["hit"] for r in rs),min_recall=min(r["recall"] for r in rs),
                            missed=[r["id"] for r in rs if not r["hit"]]))
    return dict(k=k,queries=len(rows),groups=len(details),all_hit_groups=sum(r["all_hit"] for r in details),
                any_hit_groups=sum(r["any_hit"] for r in details),
                no_hit_groups=sum(not r["any_hit"] for r in details),
                macro_min_recall=sum(r["min_recall"] for r in details)/len(details),details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl");p.add_argument("--k",type=int,default=3)
    a=p.parse_args()
    try:
        with open(a.jsonl,encoding="utf-8") as f:r=report((json.loads(l) for l in f if l.strip()),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
