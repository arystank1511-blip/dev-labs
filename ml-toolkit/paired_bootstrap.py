"""Paired bootstrap interval for a mean per-case metric delta.

CSV: id,baseline,candidate, numeric finite values. Resample whole pairs with
replacement. Example: --samples 2000 --seed 42. Descriptive percentile
interval, assumes independent cases; use --group-column for cluster resampling (all rows within a sampled group).
"""
import argparse
import csv
import json
import math
from random import Random
from collections import defaultdict
from statistics import fmean


def estimate(rows, samples, seed, group_column=None):
    if type(samples) is not int or not 100 <= samples <= 100000:
        raise ValueError("samples must be 100..100000")
    data, seen = [], set()
    groups=defaultdict(list)
    for row in rows:
        key = row["id"]
        a, b = float(row["baseline"]), float(row["candidate"])
        delta = b-a
        if not key.strip() or key in seen or not math.isfinite(delta):
            raise ValueError("unique paired IDs and finite deltas required")
        seen.add(key)
        data.append(delta)
        if group_column is not None:
            group=row[group_column]
            if not isinstance(group,str) or not group.strip():
                raise ValueError("nonempty cluster group required")
            groups[group].append(delta)
    if len(data) < 2 or len(data)*samples > 10000000:
        raise ValueError("require >=2 pairs and at most 10 million draws")
    rng = Random(seed)
    n = len(data)
    if group_column is None:
        means=sorted(fmean(rng.choices(data,k=n)) for _ in range(samples))
        extra={}
    else:
        if len(groups)<2 or max(map(len,groups.values()))*len(groups)*samples>10_000_000:
            raise ValueError("need >=2 clusters and bounded draws")
        blocks=[groups[k] for k in sorted(groups)]
        means=sorted(fmean(x for block in rng.choices(blocks,k=len(blocks)) for x in block)
                     for _ in range(samples))
        extra={"clusters":len(blocks)}

    return dict(pairs=n, samples=samples, seed=seed, mean_delta=fmean(data),
                lower_95=means[max(0, math.ceil(.025*samples)-1)],
                upper_95=means[math.ceil(.975*samples)-1],**extra)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--samples", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--group-column",help="Optional group column for correlated pairs")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            r = estimate(csv.DictReader(f), args.samples, args.seed,args.group_column)
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(r, indent=2))


if __name__ == "__main__":
    main()
