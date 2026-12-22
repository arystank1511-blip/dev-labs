"""Audit text leakage between named data splits from CSV: id,split,text."""
import argparse
import csv
import json
import unicodedata
from collections import defaultdict


def fingerprint(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def audit(rows):
    groups = defaultdict(list)
    ids = set()
    for row in rows:
        key, split, text = (row.get(k) for k in ("id", "split", "text"))
        if not all(isinstance(v, str) and v.strip() for v in (key, split, text)) or key in ids:
            raise ValueError("each record needs a unique id, split and nonempty text")
        ids.add(key)
        groups[fingerprint(text)].append((key, split))
    if not ids:
        raise ValueError("empty dataset")
    leaks = []
    for records in groups.values():
        splits = sorted({split for _, split in records})
        if len(splits) > 1:
            leaks.append({"ids": sorted(key for key, _ in records), "splits": splits})
    return {"rows": len(ids), "cross_split_groups": len(leaks),
            "affected_rows": sum(len(x["ids"]) for x in leaks),
            "groups": sorted(leaks, key=lambda x: x["ids"])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            report = audit(csv.DictReader(f))
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report["groups"]))


if __name__ == "__main__":
    raise SystemExit(main())
