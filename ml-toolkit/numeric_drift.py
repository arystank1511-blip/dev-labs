"""Compare univariate numeric distributions from two CSVs (column value).

Computes the empirical Kolmogorov-Smirnov distance and one-dimensional
Wasserstein-1 distance using all observed support points. No p-value,
significance claim or automatic drift threshold. Units follow input values.
"""
import argparse
from collections import Counter
import csv
import json
import math


def compare(reference,current):
    def counts(rows):
        c=Counter()
        for row in rows:
            value=float(row["value"])
            if not math.isfinite(value):
                raise ValueError("finite values required")
            c[value]+=1
        if not c:
            raise ValueError("empty sample")
        return c
    a,b=counts(reference),counts(current)
    n,m=sum(a.values()),sum(b.values())
    cumulative_a=cumulative_b=0
    ks=wasserstein=0.0
    prev=None
    gap=0.0
    for x in sorted(a.keys()|b.keys()):
        if prev is not None and gap:
            wasserstein+=gap*(x-prev)
        cumulative_a+=a[x]
        cumulative_b+=b[x]
        gap=abs(cumulative_a/n-cumulative_b/m)
        ks=max(ks,gap)
        prev=x
    if not math.isfinite(wasserstein):
        raise ValueError("distance outside floating-point range")
    return dict(reference_n=n,current_n=m,ks_distance=ks,wasserstein_1=wasserstein)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference")
    p.add_argument("current")
    args=p.parse_args()
    try:
        with open(args.reference,encoding="utf-8",newline="") as a,open(args.current,encoding="utf-8",newline="") as b:
            result=compare(csv.DictReader(a),csv.DictReader(b))
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
