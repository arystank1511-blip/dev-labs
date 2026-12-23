"""Compare binary decision thresholds on CSV columns score,label (0 or 1).

Example: python threshold_report.py data.csv --thresholds 0.3 0.5 0.8
Scores are not assumed calibrated; use validation, not held-out test data,
to choose a threshold. A score >= threshold predicts positive.
"""
import argparse
import csv
import json
import math


def evaluate(rows, thresholds, costs=None):
    if costs is not None and (len(costs)!=2 or any(not math.isfinite(c) or c<0 for c in costs)):
        raise ValueError("false-positive and false-negative costs must be finite and nonnegative")
    data = []
    for row in rows:
        score, label = float(row["score"]), row["label"]
        if not math.isfinite(score) or label not in ("0", "1"):
            raise ValueError("finite score and binary label required")
        data.append((score, int(label)))
    if not data or not thresholds or any(not math.isfinite(t) for t in thresholds):
        raise ValueError("nonempty data and finite thresholds required")
    report = []
    for t in thresholds:
        tp = sum(s >= t and y == 1 for s, y in data)
        fp = sum(s >= t and y == 0 for s, y in data)
        fn = sum(s < t and y == 1 for s, y in data)
        tn = len(data) - tp - fp - fn
        ratio = lambda num, den: num / den if den else None
        report.append(dict(threshold=t, tp=tp, fp=fp, fn=fn, tn=tn,
                           precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn),
                           f1=ratio(2 * tp, 2 * tp + fp + fn),
                           **({"weighted_error_cost":fp*costs[0]+fn*costs[1]} if costs is not None else {})))
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--thresholds", nargs="+", type=float, required=True)
    p.add_argument("--costs",type=float,nargs=2,metavar=("FP","FN"),help="Optional costs in a common unit; do not tune on holdout data")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            report = evaluate(csv.DictReader(f), args.thresholds,args.costs)
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
