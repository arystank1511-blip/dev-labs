"""Create leakage-aware train/test assignment from CSV id,group.

Example: python group_split.py corpus.csv --test-fraction .2 --seed 42.
The seeded greedy allocation approximates row count without splitting any
group. It cannot guarantee distribution or label balance; inspect both splits. --method exact finds a
nearest reachable nonempty row count for small datasets (<= 2M DP steps).
"""
import argparse
import csv
import json
from collections import defaultdict
from random import Random


def exact_groups(groups, order, target):
    # Each sum keeps the first predecessor in seeded order; take a snapshot
    # before each group so that no group can be reused within that step.
    total=sum(map(len,groups.values()))
    if total*len(groups)>2_000_000:
        raise ValueError("exact split too large; use greedy")
    predecessor={0:None}
    for group in order:
        size=len(groups[group])
        for subtotal in list(predecessor):
            new=subtotal+size
            if new<total and new not in predecessor:
                predecessor[new]=(subtotal,group)
    closest=min((n for n in predecessor if n),key=lambda n:(abs(n-target),n))
    selected=set()
    count=closest
    while count:
        count, group=predecessor[count]
        selected.add(group)
    return selected,closest


def assign(rows, fraction, seed, method="greedy"):
    if not 0 < fraction < 1:
        raise ValueError("test fraction must be between 0 and 1")
    groups, ids = defaultdict(list), set()
    for row in rows:
        key, group = row["id"], row["group"]
        if not key.strip() or not group.strip() or key in ids:
            raise ValueError("unique IDs and nonempty group required")
        ids.add(key)
        groups[group].append(key)
    if len(groups) < 2:
        raise ValueError("at least two groups required")
    order = sorted(groups)
    Random(seed).shuffle(order)
    target = len(ids) * fraction
    if method == "exact":
        selected,count=exact_groups(groups,order,target)
    elif method == "greedy":
        selected,count=greedy_groups(groups,order,target)
    else:
        raise ValueError("unknown split method")
    return {"rows": len(ids), "test_rows": count, "test_fraction": count / len(ids),
            "assignments": sorted([{"id": key, "split": "test" if group in selected else "train"}
                                    for group, keys in groups.items() for key in keys], key=lambda r: r["id"])}


def greedy_groups(groups,order,target):
    selected,count=set(),0
    for group in order:
        n = len(groups[group])
        if len(selected) < len(groups) - 1 and abs(count + n - target) < abs(count - target):
            selected.add(group)
            count += n
    if not selected:
        chosen = min(order, key=lambda g: abs(len(groups[g]) - target))
        selected.add(chosen)
        count = len(groups[chosen])
    return selected,count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--test-fraction", type=float, default=.2)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--method", choices=("greedy","exact"), default="greedy")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            result = assign(csv.DictReader(f), args.test_fraction, args.seed, args.method)
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
