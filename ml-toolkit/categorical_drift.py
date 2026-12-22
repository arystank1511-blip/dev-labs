"""Compare category distributions from two CSVs with column category.

Reports total variation distance (0=same, 1=disjoint) and per-category
proportions including unseen categories. This describes distribution shift,
not whether the shift is statistically significant or harms a model.
"""
import argparse
from collections import Counter
import csv
import json


def compare(reference, current):
    def counts(rows):
        c = Counter()
        for row in rows:
            label = row["category"]
            if not label.strip():
                raise ValueError("nonempty category required")
            c[label] += 1
        if not c:
            raise ValueError("empty sample")
        return c
    a, b = counts(reference), counts(current)
    na, nb = sum(a.values()), sum(b.values())
    details = {category: {"reference_n": a[category], "current_n": b[category],
                          "reference_share": a[category]/na, "current_share": b[category]/nb}
               for category in sorted(a.keys() | b.keys())}
    distance = .5 * sum(abs(x["reference_share"] - x["current_share"]) for x in details.values())
    return dict(reference_n=na,current_n=nb,total_variation=distance,
                unseen=sorted(b.keys()-a.keys()), missing=sorted(a.keys()-b.keys()), categories=details)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference")
    p.add_argument("current")
    args = p.parse_args()
    try:
        with open(args.reference, encoding="utf-8", newline="") as a, open(args.current, encoding="utf-8", newline="") as b:
            result = compare(csv.DictReader(a), csv.DictReader(b))
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
