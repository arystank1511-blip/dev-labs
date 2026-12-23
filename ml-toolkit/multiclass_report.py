"""Evaluate multiclass predictions from CSV: id,actual,predicted.

Reports explicit confusion counts, accuracy, per-class precision/recall/F1
and macro F1 over classes with actual or predicted support. Undefined
precision/recall are null rather than silently counted as 0.
"""
import argparse
from collections import Counter
import csv
import json


def evaluate(rows):
    seen=set()
    pairs=Counter()
    for row in rows:
        key,a,b=(row.get(k) for k in ("id","actual","predicted"))
        if not all(isinstance(v,str) and v.strip() for v in (key,a,b)) or key in seen:
            raise ValueError("unique ID, actual and predicted labels required")
        seen.add(key)
        pairs[a,b]+=1
    if not seen:
        raise ValueError("empty records")
    labels=sorted({x for pair in pairs for x in pair})
    stats={}
    for label in labels:
        tp=pairs[label,label]
        support=sum(pairs[label,l] for l in labels)
        predicted=sum(pairs[l,label] for l in labels)
        stats[label]=dict(support=support,predicted=predicted,
                          precision=tp/predicted if predicted else None,
                          recall=tp/support if support else None,
                          f1=2*tp/(support+predicted))
    return dict(rows=len(seen),accuracy=sum(pairs[l,l] for l in labels)/len(seen),
                macro_f1=sum(r["f1"] for r in stats.values())/len(labels),
                labels=labels,confusion=[[pairs[a,b] for b in labels] for a in labels],per_class=stats)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            result=evaluate(csv.DictReader(f))
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
