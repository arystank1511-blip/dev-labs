"""Compare serving configurations on the exact same evaluation cases.

CSV: config,case_id,passed (0/1),latency_ms,cost_units. Costs are supplied
by the caller in the same nonnegative unit, not fetched or estimated.
Each attempted case counts, including failed answers and their latency.
Report feasible non-dominated configurations; never choose a winner by
an arbitrary weighted sum. Quality is the observed pass fraction only.
"""
import argparse
import csv
from collections import defaultdict
import json
import math


def number(x):
    v = float(x)
    if not math.isfinite(v) or v < 0:
        raise ValueError("finite nonnegative numbers required")
    return v


def compare(rows, min_pass_rate=0.0, max_p95_ms=None, max_mean_cost=None):
    quality = number(min_pass_rate)
    if quality > 1:
        raise ValueError("minimum pass rate must be <= 1")
    latency = None if max_p95_ms is None else number(max_p95_ms)
    cost = None if max_mean_cost is None else number(max_mean_cost)
    configs = defaultdict(dict)
    for row in rows:
        key, case, passed = row["config"],row["case_id"],row["passed"]
        if (not key.strip() or not case.strip() or case in configs[key] or passed not in ("0","1")):
            raise ValueError("unique (config, case_id) and binary passed label required")
        configs[key][case] = (int(passed),number(row["latency_ms"]),number(row["cost_units"]))
    if not configs:
        raise ValueError("empty comparison")
    cases = set(next(iter(configs.values())))
    if any(set(group) != cases for group in configs.values()):
        raise ValueError("all configurations must contain identical case IDs")
    summaries = []
    for key, group in sorted(configs.items()):
        n = len(group)
        success = sum(row[0] for row in group.values())
        times = sorted(row[1] for row in group.values())
        mean_cost = sum(row[2]/n for row in group.values())
        if not math.isfinite(mean_cost):
            raise ValueError("mean cost overflow")
        p95 = times[math.ceil(.95*n)-1]
        failures = []
        if success/n < quality: failures.append("pass_rate")
        if latency is not None and p95 > latency: failures.append("p95_ms")
        if cost is not None and mean_cost > cost: failures.append("mean_cost")
        summaries.append(dict(config=key,passed=success,cases=n,pass_rate=success/n,
                              p95_ms=p95,mean_cost=mean_cost,feasible=not failures,
                              violated=failures))
    feasible = [r for r in summaries if r["feasible"]]
    def dominates(a,b):
        x=(a["pass_rate"],-a["p95_ms"],-a["mean_cost"])
        y=(b["pass_rate"],-b["p95_ms"],-b["mean_cost"])
        return all(v>=w for v,w in zip(x,y)) and x!=y
    frontier=[]
    for r in summaries:
        r["dominated_by"]=[s["config"] for s in feasible if r["feasible"] and dominates(s,r)]
        if r["feasible"] and not r["dominated_by"]:
            frontier.append(r["config"])
    return dict(cases=len(cases),frontier=frontier,configurations=summaries,
                limits=dict(min_pass_rate=quality,max_p95_ms=latency,max_mean_cost=cost))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--min-pass-rate",type=float,default=0.0)
    p.add_argument("--max-p95-ms",type=float)
    p.add_argument("--max-mean-cost",type=float)
    a=p.parse_args()
    try:
        with open(a.csv,encoding="utf-8",newline="") as f:
            result=compare(csv.DictReader(f),a.min_pass_rate,a.max_p95_ms,a.max_mean_cost)
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))
    return int(not result["frontier"])


if __name__=="__main__":
    raise SystemExit(main())
