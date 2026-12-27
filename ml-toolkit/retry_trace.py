"""Summarize sequential retry attempts by logical request, not HTTP call.

CSV: request_id,attempt,status,elapsed_ms,wait_before_ms. Attempts start at
one, increase without gaps, and never follow success. Status: ok, timeout,
error. Elapsed includes each attempt; wait_before captures retry backoff
(first is zero). No concurrent retries or queue latency are modeled.
"""
import argparse
import csv
from collections import defaultdict
import json
import math


def _nonnegative(value):
    x = float(value)
    if not math.isfinite(x) or x < 0:
        raise ValueError("durations must be finite and nonnegative")
    return x


def evaluate(rows):
    groups = defaultdict(dict)
    for row in rows:
        key, raw_attempt, status = row["request_id"], row["attempt"], row["status"]
        if not isinstance(key, str) or not key.strip() or status not in ("ok","timeout","error"):
            raise ValueError("invalid request ID or status")
        attempt = int(raw_attempt)
        if str(attempt) != str(raw_attempt) or attempt < 1 or attempt in groups[key]:
            raise ValueError("unique positive attempt numbers required")
        elapsed, wait = _nonnegative(row["elapsed_ms"]),_nonnegative(row["wait_before_ms"])
        groups[key][attempt] = (status, elapsed, wait)
    if not groups:
        raise ValueError("empty trace")
    details = []
    for key, attempts in sorted(groups.items()):
        ordered = [attempts[i] for i in sorted(attempts)]
        if sorted(attempts) != list(range(1,len(attempts)+1)):
            raise ValueError(f"missing attempt for {key}")
        if ordered[0][2] != 0 or any(row[0]=="ok" for row in ordered[:-1]):
            raise ValueError(f"invalid first wait or attempt after success for {key}")
        elapsed = sum(row[1] for row in ordered)
        backoff = sum(row[2] for row in ordered)
        total = elapsed + backoff
        if not math.isfinite(total):
            raise ValueError("duration overflow")
        details.append(dict(request_id=key,attempts=len(ordered),status=ordered[-1][0],
                            first_status=ordered[0][0],elapsed_ms=elapsed,
                            backoff_ms=backoff,total_ms=total))
    success = [r for r in details if r["status"]=="ok"]
    times = sorted(r["total_ms"] for r in success)
    recovered = sum(r["first_status"]!="ok" for r in success)
    count=len(details)
    total_attempts=sum(r["attempts"] for r in details)
    return dict(requests=count,attempts=total_attempts,attempt_amplification=total_attempts/count,
                first_attempt_successes=len(success)-recovered,final_successes=len(success),
                recovered=recovered,final_failures=count-len(success),
                final_failure_rate=1-len(success)/count,
                success_p95_ms=times[math.ceil(.95*len(times))-1] if times else None,
                details=details)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    a=p.parse_args()
    try:
        with open(a.csv,encoding="utf-8",newline="") as f:
            result=evaluate(csv.DictReader(f))
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
