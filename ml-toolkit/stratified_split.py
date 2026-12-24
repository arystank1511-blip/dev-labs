"""Create seeded, label-stratified train/test ID assignment from CSV id,label.

Each label needs at least two rows; allocates rounded fraction within each
label, clamped to at least one train and test record. This does not preserve
related document groups; use group_split for grouped data.
"""
import argparse
from collections import defaultdict
import csv
import json
from random import Random
import math


def assign(rows,fraction,seed):
    if not 0<fraction<1:raise ValueError("fraction must lie in (0,1)")
    labels=defaultdict(list);seen=set()
    for r in rows:
        key,label=r.get("id"),r.get("label")
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(label,str) or not label.strip():
            raise ValueError("unique IDs and nonempty label required")
        seen.add(key);labels[label].append(key)
    if not labels or any(len(v)<2 for v in labels.values()):
        raise ValueError("each label needs at least two records")
    rng=Random(seed);assignments=[];counts={}
    for label,keys in sorted(labels.items()):
        keys=sorted(keys);rng.shuffle(keys)
        n=min(len(keys)-1,max(1,math.floor(len(keys)*fraction+.5)))
        assignments.extend(dict(id=key,split="test" if i<n else "train") for i,key in enumerate(keys))
        counts[label]=dict(train=len(keys)-n,test=n)
    return dict(rows=len(seen),by_label=counts,assignments=sorted(assignments,key=lambda x:x["id"]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--test-fraction",type=float,default=.2)
    p.add_argument("--seed",type=int,default=42)
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            r=assign(csv.DictReader(f),args.test_fraction,args.seed)
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
