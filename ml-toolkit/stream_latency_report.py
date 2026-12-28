"""Measure perceived streaming responsiveness without hiding partial requests.

CSV: request_id,status,total_ms,first_token_ms,tokens. Status completed,
error, timeout, cancelled. Blank first_token_ms means no token; token count
must agree. Latency percentiles use nearest rank. Separate all first-token
observations from completed durations and post-first-token throughput;
failed or cancelled traces do not appear as completed requests.
"""
import argparse
import csv
import json
import math


def duration(x):
    v=float(x)
    if not math.isfinite(v) or v<0:raise ValueError("finite nonnegative duration required")
    return v


def quantile(items,p):
    values=sorted(items)
    return values[math.ceil(p*len(values))-1] if values else None


def evaluate(rows):
    seen=set()
    results={"completed":0,"error":0,"timeout":0,"cancelled":0}
    first=[]
    completed=[]
    rates=[]
    partial=0
    details=[]
    for row in rows:
        key,status=row["request_id"],row["status"]
        if not isinstance(key,str) or not key.strip() or key in seen or status not in results:
            raise ValueError("unique request ID and valid status required")
        seen.add(key)
        results[status]+=1
        total=duration(row["total_ms"])
        tokens=int(row["tokens"])
        if str(tokens)!=str(row["tokens"]) or tokens<0:raise ValueError("nonnegative integer tokens required")
        ttft=None if row["first_token_ms"]=="" else duration(row["first_token_ms"])
        if (ttft is None)!=(tokens==0) or ttft is not None and ttft>total:
            raise ValueError("inconsistent first token, duration or token count")
        if ttft is not None:first.append(ttft)
        if status=="completed":
            completed.append(total)
            # First token already arrived; subsequent tokens only.
            if tokens>1 and total>ttft:
                rate=(tokens-1)*1000/(total-ttft)
                if not math.isfinite(rate):raise ValueError("throughput overflow")
                rates.append(rate)
        elif tokens:
            partial+=1
        details.append(dict(request_id=key,status=status,tokens=tokens,total_ms=total,first_token_ms=ttft))
    if not seen:raise ValueError("empty stream trace")
    return dict(requests=len(seen),statuses=results,first_token_observed=len(first),
                no_token=len(seen)-len(first),partial_noncompleted=partial,
                completion_rate=results["completed"]/len(seen),first_token_p95_ms=quantile(first,.95),
                completed_p95_ms=quantile(completed,.95),throughput_observations=len(rates),
                completed_post_first_p50_tokens_per_s=quantile(rates,.5),details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv")
    a=p.parse_args()
    try:
        with open(a.csv,encoding="utf-8",newline="") as f:r=evaluate(csv.DictReader(f))
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
