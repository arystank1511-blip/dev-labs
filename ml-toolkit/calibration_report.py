"""Binary probability calibration: CSV columns probability,label (0 or 1).

Use --bins 10 for equal-width reliability bins, Brier score and ECE.
This is descriptive: small or shifted datasets do not establish calibration.
"""
import argparse
import csv
import json


def evaluate(rows, bins):
    if type(bins) is not int or not 1 <= bins <= 1000:
        raise ValueError("bins must be 1..1000")
    buckets = [[] for _ in range(bins)]
    count, squared = 0, 0.0
    for row in rows:
        prob, label = float(row["probability"]), row["label"]
        if not 0 <= prob <= 1 or label not in ("0", "1"):
            raise ValueError("probability [0,1] and binary label required")
        y = int(label)
        buckets[min(bins - 1, int(prob * bins))].append((prob, y))
        count += 1
        squared += (prob - y) ** 2
    if not count:
        raise ValueError("empty data")
    details = []
    ece = 0.0
    for i, bucket in enumerate(buckets):
        n = len(bucket)
        if n:
            pred = sum(p for p, _ in bucket) / n
            observed = sum(y for _, y in bucket) / n
            ece += n / count * abs(pred - observed)
        else:
            pred = observed = None
        details.append(dict(lower=i / bins, upper=(i + 1) / bins, count=n,
                            mean_probability=pred, observed_rate=observed))
    return dict(rows=count, brier=squared / count, ece=ece, bins=details)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--bins", type=int, default=10)
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            report = evaluate(csv.DictReader(f), args.bins)
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
