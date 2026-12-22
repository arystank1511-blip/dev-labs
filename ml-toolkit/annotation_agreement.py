"""Compare two annotators on CSV: id,label_a,label_b.

Returns raw agreement, expected chance agreement, Cohen's kappa and a
confusion table. Kappa is undefined when chance agreement equals one.
Agreement measures consistency, not ground-truth correctness.
"""
import argparse
import csv
from collections import Counter
import json


def agreement(rows):
    a, b, joint, ids = Counter(), Counter(), Counter(), set()
    for row in rows:
        key, x, y = (row[k] for k in ("id","label_a","label_b"))
        if not all(v.strip() for v in (key, x, y)) or key in ids:
            raise ValueError("unique ID and two nonempty labels required")
        ids.add(key)
        a[x] += 1
        b[y] += 1
        joint[x, y] += 1
    if not ids:
        raise ValueError("no paired labels")
    n = len(ids)
    labels = sorted(a.keys() | b.keys())
    observed = sum(joint[l,l] for l in labels) / n
    expected_count = sum(a[l]*b[l] for l in labels)
    expected = expected_count / (n*n)
    return dict(n=n, raw_agreement=observed, expected_agreement=expected,
                kappa=(observed-expected)/(1-expected) if expected_count != n*n else None,
                labels=labels, confusion=[[joint[x,y] for y in labels] for x in labels])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            result = agreement(csv.DictReader(f))
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
