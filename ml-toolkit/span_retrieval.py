"""Evaluate localization of ranked time or character intervals.

JSONL id,gold,ranked. Each interval is [start,end], finite numeric half-open
bounds on the same coordinate system. Computes first hit at minimum IoU
and best IoU@k. Gold intervals are acceptable alternatives, not all needed.
Touching intervals have zero overlap. Use separate captures for modalities.
"""
import argparse
import json
import math


def intervals(seq):
    if not isinstance(seq,list):raise ValueError("interval lists required")
    out=[]
    for span in seq:
        if (not isinstance(span,list) or len(span)!=2 or
                any(type(v) not in (int,float) or not math.isfinite(v) for v in span) or not 0<=span[0]<span[1]):
            raise ValueError("finite nonnegative half-open intervals required")
        out.append(tuple(span))
    if len(out)!=len(set(out)):raise ValueError("duplicate intervals")
    return out


def iou(a,b):
    intersection=max(0,min(a[1],b[1])-max(a[0],b[0]))
    union=(a[1]-a[0])+(b[1]-b[0])-intersection
    return intersection/union


def evaluate(rows,k,minimum):
    if type(k) is not int or k<1 or type(minimum) not in (int,float) or not 0<minimum<=1:
        raise ValueError("positive k and 0 < minimum <= 1 required")
    seen=set();details=[]
    for r in rows:
        key=r.get("id")
        if not isinstance(key,str) or not key.strip() or key in seen:raise ValueError("unique query IDs required")
        gold,rank=intervals(r.get("gold")),intervals(r.get("ranked"))
        if not gold:raise ValueError("nonempty gold required")
        seen.add(key)
        scores=[max(iou(x,g) for g in gold) for x in rank[:k]]
        first=next((i for i,s in enumerate(scores,1) if s>=minimum),None)
        details.append(dict(id=key,hit=first is not None,first_hit_rank=first,best_iou=max(scores,default=0)))
    if not details:raise ValueError("empty queries")
    return dict(k=k,minimum_iou=minimum,queries=len(details),hits=sum(r["hit"] for r in details),
                mean_best_iou=sum(r["best_iou"] for r in details)/len(details),details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl");p.add_argument("--k",type=int,default=3);p.add_argument("--iou",type=float,default=.5)
    a=p.parse_args()
    try:
        with open(a.jsonl,encoding="utf-8") as f:r=evaluate((json.loads(l) for l in f if l.strip()),a.k,a.iou)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
