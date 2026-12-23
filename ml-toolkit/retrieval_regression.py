"""Compare two ranking captures on the same labeled queries.

Reference/candidate JSONL each use id,gold,ranked as in retrieval_metrics.
Rejects missing IDs or changed gold labels. Counts fixes and regressions on
hit and recall; --fail-on-regression exits 1 on any decreased recall.
"""
import argparse
import json

from retrieval_metrics import evaluate


def compare(reference,candidate,k):
    reference,candidate=list(reference),list(candidate)
    a,b=evaluate(reference,k),evaluate(candidate,k)
    gold_a={r["id"]:set(r["gold"]) for r in reference}
    gold_b={r["id"]:set(r["gold"]) for r in candidate}
    if gold_a!=gold_b:
        raise ValueError("query IDs and gold labels must match across captures")
    ra={r["id"]:r for r in a["details"]}
    rb={r["id"]:r for r in b["details"]}
    changes={}
    for metric in ("hit","recall","reciprocal_rank","ndcg"):
        # nDCG uses floating arithmetic; ignore roundoff only.
        delta={key:rb[key][metric]-ra[key][metric] for key in ra}
        changes[metric]=dict(before=a["macro"][metric],after=b["macro"][metric],
                            improved=sorted(k for k,v in delta.items() if v>1e-12),
                            regressed=sorted(k for k,v in delta.items() if v< -1e-12))
    return dict(k=k,queries=len(ra),changes=changes)


def read(path):
    with open(path,encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference")
    p.add_argument("candidate")
    p.add_argument("--k",type=int,default=3)
    p.add_argument("--fail-on-regression",action="store_true")
    args=p.parse_args()
    try:
        r=compare(read(args.reference),read(args.candidate),args.k)
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))
    return int(args.fail_on_regression and bool(r["changes"]["recall"]["regressed"]))


if __name__=="__main__":
    raise SystemExit(main())
