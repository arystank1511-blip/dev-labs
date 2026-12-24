"""Exact paired sign test for binary per-case outcomes from CSV.

id,baseline,candidate each 0/1 except ID. Counts discordant pairs separately
from both-pass/both-fail; two-sided conditional binomial p-value for symmetry
under independent pairs. No effect-size or generalization claim.
"""
import argparse
import csv
import json
import math
from collections import Counter


def evaluate(rows):
    counts=Counter();seen=set()
    for r in rows:
        key,a,b=(r.get(k) for k in ("id","baseline","candidate"))
        if not isinstance(key,str) or not key.strip() or key in seen or a not in ("0","1") or b not in ("0","1"):
            raise ValueError("unique ID and binary paired outcomes required")
        seen.add(key);counts[a,b]+=1
    if not seen:raise ValueError("empty paired rows")
    wins,losses=counts["0","1"],counts["1","0"]
    n=wins+losses
    if n>10000:raise ValueError("too many discordant pairs for exact integer calculation")
    p=min(1,2*sum(math.comb(n,k) for k in range(min(wins,losses)+1))/(2**n)) if n else 1.0
    return dict(pairs=len(seen),candidate_only=wins,baseline_only=losses,
                both_pass=counts["1","1"],both_fail=counts["0","0"],
                discordant=n,paired_delta=(wins-losses)/len(seen),p_two_sided=p)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            result=evaluate(csv.DictReader(f))
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
