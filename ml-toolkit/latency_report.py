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


def gate(report, limits):
    if not isinstance(limits,dict) or not limits:
        raise ValueError("limits must be a nonempty operation mapping")
    failures=[]
    for op, rule in sorted(limits.items()):
        if not isinstance(rule,dict) or set(rule)!={"max_p95_ms","max_failure_rate","min_success"}:
            raise ValueError("each operation needs max_p95_ms, max_failure_rate, min_success")
        p95,errors,minimum=(rule[k] for k in ("max_p95_ms","max_failure_rate","min_success"))
        if (type(p95) not in (float,int) or not math.isfinite(p95) or p95<0
                or type(errors) not in (float,int) or not 0<=errors<=1
                or type(minimum) is not int or minimum<1):
            raise ValueError("invalid SLO limit")
        row=report.get(op)
        if row is None:
            failures.append(dict(operation=op,reason="missing operation"))
            continue
        if row["successful"]<minimum:
            failures.append(dict(operation=op,reason="insufficient successes"))
        if row["p95_ms"] is not None and row["p95_ms"]>p95:
            failures.append(dict(operation=op,reason="p95 exceeded"))
        if row["failure_rate"]>errors:
            failures.append(dict(operation=op,reason="failure rate exceeded"))
    return failures


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--limits",help="Optional JSON SLO limits keyed by operation")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f:
            report = evaluate(csv.DictReader(f))
        failures=None
        if args.limits:
            with open(args.limits,encoding="utf-8") as f:
                failures=gate(report,json.load(f))
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report if failures is None else {"operations":report,"failures":failures}, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
