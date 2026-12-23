"""Evaluate abstention choices on labeled validation CSV: score,correct (0/1).

Higher score means more trusted; no assumption of calibrated confidence.
Accept score >= threshold. Report coverage, accepted error rate (null if no
accepts), counts. Do not tune a threshold on a final test set.
"""
import argparse
import csv
import json
import math


def evaluate(rows,thresholds):
    data=[]
    for row in rows:
        s,y=float(row["score"]),row["correct"]
        if not math.isfinite(s) or y not in ("0","1"):
            raise ValueError("finite score and binary correctness required")
        data.append((s,int(y)))
    if not data or not thresholds or any(not math.isfinite(t) for t in thresholds):
        raise ValueError("nonempty data and finite thresholds required")
    out=[]
    for threshold in thresholds:
        accepted=[y for s,y in data if s>=threshold]
        count=len(accepted)
        wrong=count-sum(accepted)
        out.append(dict(threshold=threshold,total=len(data),accepted=count,
                        abstained=len(data)-count,wrong=wrong,coverage=count/len(data),
                        selective_error=wrong/count if count else None))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--thresholds",type=float,nargs="+",required=True)
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            result=evaluate(csv.DictReader(f),args.thresholds)
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
