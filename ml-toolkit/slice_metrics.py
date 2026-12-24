"""Report binary classification metrics by declared subgroup.

CSV id,slice,actual,predicted (0/1). No sensitive group attributes inferred.
Reports confusion counts, support, accuracy, precision and recall, with
null for undefined ratios and a low-support indicator (not a significance test).
"""
import argparse
import csv
import json
from collections import defaultdict


def evaluate(rows,min_support=10):
    if type(min_support) is not int or min_support<1:raise ValueError("positive min support required")
    groups=defaultdict(list);seen=set()
    for row in rows:
        key,s,a,b=(row.get(k) for k in ("id","slice","actual","predicted"))
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(s,str) or not s.strip() or a not in ("0","1") or b not in ("0","1"):
            raise ValueError("unique IDs, slice and binary labels required")
        seen.add(key);groups[s].append((a,b))
    if not seen:raise ValueError("empty rows")
    def report(pairs):
        n=len(pairs)
        tp=sum(a==b=="1" for a,b in pairs);tn=sum(a==b=="0" for a,b in pairs)
        fp=sum(a=="0" and b=="1" for a,b in pairs);fn=n-tp-tn-fp
        return dict(n=n,tp=tp,tn=tn,fp=fp,fn=fn,accuracy=(tp+tn)/n,
                    precision=tp/(tp+fp) if tp+fp else None,
                    recall=tp/(tp+fn) if tp+fn else None,low_support=n<min_support)
    return dict(overall=report([pair for pairs in groups.values() for pair in pairs]),
                by_slice={k:report(groups[k]) for k in sorted(groups)})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--min-support",type=int,default=10)
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            r=evaluate(csv.DictReader(f),args.min_support)
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
