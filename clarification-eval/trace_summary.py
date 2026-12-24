"""Summarize capture reliability without exposing response content.

Trace JSONL and label-free briefs JSONL must cover identical IDs, including
failed calls. Legacy rows lacking completion metadata are counted as unknown,
not stop or zero tokens. Counts are transport/format diagnostics, not semantic quality.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from local_probe import load_prompts
from prompt_check import read_rows


def summarize(expected,trace):
    if set(expected)!=trace.keys() or len(set(expected))!=len(expected):
        raise ValueError("trace must contain exactly one row for every expected ID")
    stop=Counter();failures=Counter()
    counts=Counter();totals=Counter()
    for key,row in trace.items():
        reason=row.get("finish_reason")
        if reason is not None and (not isinstance(reason,str) or not reason.strip()):
            raise ValueError(f"{key}: invalid finish reason")
        stop[reason or "unknown"]+=1
        if "error" in row:
            failures["response_error" if "response" in row else "request_error"]+=1
        elif not isinstance(row.get("response"),str) or not row["response"].strip():
            raise ValueError(f"{key}: trace has neither error nor nonempty response")
        usage=row.get("usage")
        if usage is not None and not isinstance(usage,dict):
            raise ValueError(f"{key}: invalid usage")
        for field in ("prompt_tokens","completion_tokens","total_tokens"):
            value=(usage or {}).get(field)
            if value is not None:
                if type(value) is not int or value<0:
                    raise ValueError(f"{key}: invalid usage count")
                counts[field]+=1;totals[field]+=value
    n=len(expected)
    if n==0:raise ValueError("no cases")
    return dict(attempted=n,valid=n-sum(failures.values()),failures=dict(failures),
                finish_reasons=dict(stop),usage={field:dict(observed=counts[field],
                    missing=n-counts[field],sum=totals[field] if counts[field] else None)
                    for field in ("prompt_tokens","completion_tokens","total_tokens")})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("briefs",type=Path)
    p.add_argument("trace")
    args=p.parse_args()
    try:
        r=summarize([key for key,_ in load_prompts(args.briefs)],read_rows(args.trace))
    except (OSError,ValueError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":
    main()
