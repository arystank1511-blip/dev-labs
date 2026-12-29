"""Compare actual rendered-prompt token admission across aligned configurations.

CSV: config,case_id,prompt_tokens,requested_output,context_limit,output_limit.
Token counts must come from the exact rendered prompt and appropriate
tokenizer (not character counts or summed segments). Limits are supplied by
caller. Admission requires prompt+reserved output <= context_limit and
requested output <= output_limit; no automatic trimming or model calls.
"""
import argparse
from collections import defaultdict
import csv
import json


def integer(value,minimum):
    parsed=int(value)
    if str(parsed)!=str(value) or parsed<minimum:raise ValueError("invalid integer token count")
    return parsed


def evaluate(rows):
    groups=defaultdict(dict)
    for row in rows:
        cfg,case=row["config"],row["case_id"]
        if not cfg.strip() or not case.strip() or case in groups[cfg]:
            raise ValueError("unique config/case IDs required")
        prompt=integer(row["prompt_tokens"],0)
        requested=integer(row["requested_output"],1)
        context=integer(row["context_limit"],1)
        output=integer(row["output_limit"],1)
        headroom=context-prompt-requested
        reasons=[]
        if headroom<0:reasons.append("context_limit")
        if requested>output:reasons.append("output_limit")
        groups[cfg][case]=dict(case_id=case,admitted=not reasons,prompt_tokens=prompt,
                               context_headroom=headroom,output_headroom=output-requested,reasons=reasons)
    if not groups:raise ValueError("empty token admission matrix")
    expected=set(next(iter(groups.values())))
    if any(set(group)!=expected for group in groups.values()):
        raise ValueError("case IDs must align across configurations")
    return dict(cases=len(expected),all_admitted=all(row["admitted"] for group in groups.values() for row in group.values()),
                configs={cfg:dict(admitted=sum(row["admitted"] for row in group.values()),
                                  peak_prompt_tokens=max(row["prompt_tokens"] for row in group.values()),
                                  min_context_headroom=min(row["context_headroom"] for row in group.values()),
                                  details=[group[key] for key in sorted(group)])
                         for cfg,group in sorted(groups.items())})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv");a=p.parse_args()
    try:
        with open(a.csv,encoding="utf-8",newline="") as f:r=evaluate(csv.DictReader(f))
    except (OSError,ValueError,KeyError,TypeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["all_admitted"])


if __name__=="__main__":raise SystemExit(main())
