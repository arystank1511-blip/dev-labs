"""Report latency and failures per operation from CSV: operation,ms,status.

status is ok, timeout, or error. Percentiles use nearest rank on successful
calls only; failures are reported separately rather than hidden in averages.
"""
import argparse
import csv
import json
from collections import defaultdict
import math


def evaluate(rows):
    groups = defaultdict(list)
    for row in rows:
        op, status, ms = row["operation"], row["status"], float(row["ms"])
        if not op.strip() or status not in ("ok", "timeout", "error") or not math.isfinite(ms) or ms < 0:
            raise ValueError("invalid operation, status or duration")
        groups[op].append((status, ms))
    if not groups:
        raise ValueError("empty data")
    result = {}
    for op, group in sorted(groups.items()):
        times = sorted(ms for status, ms in group if status == "ok")
        def nearest_rank(p):
            return times[math.ceil(p * len(times)) - 1] if times else None
        errors = sum(s == "error" for s, _ in group)
        timeouts = sum(s == "timeout" for s, _ in group)
        result[op] = dict(total=len(group), successful=len(times), errors=errors, timeouts=timeouts,
                          failure_rate=(errors + timeouts) / len(group),
                          p50_ms=nearest_rank(.5), p95_ms=nearest_rank(.95), p99_ms=nearest_rank(.99))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            report = evaluate(csv.DictReader(f))
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
