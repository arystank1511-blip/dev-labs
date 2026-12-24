"""Align separate gold and ranking files before retrieval evaluation.

Gold JSONL: id,gold. Rankings JSONL: id,ranked (optionally scores).
Requires exact ID coverage; prohibits silently filling absent predictions
with empty rankings. Output id,gold,ranked only, deterministic order.
"""
import argparse
import json
from retrieval_metrics import evaluate


def index(rows,field):
    out={}
    for r in rows:
        key=r.get("id")
        if not isinstance(key,str) or not key.strip() or key in out or field not in r:
            raise ValueError(f"unique ID and {field} required")
        out[key]=r[field]
    if not out:raise ValueError("empty rows")
    return out


def join(gold,rankings):
    a,b=index(gold,"gold"),index(rankings,"ranked")
    if a.keys()!=b.keys():
        raise ValueError(f"missing rankings: {sorted(a.keys()-b.keys())}; unexpected rankings: {sorted(b.keys()-a.keys())}")
    rows=[dict(id=k,gold=a[k],ranked=b[k]) for k in sorted(a)]
    evaluate(rows,1)
    return rows


def read(path):
    with open(path,encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gold")
    p.add_argument("rankings")
    args=p.parse_args()
    try:result=join(read(args.gold),read(args.rankings))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for r in result: print(json.dumps(r,ensure_ascii=False))


if __name__=="__main__":
    main()
