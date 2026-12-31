"""Merge explicit partial review files without silently overwriting conflicts.

All decisions must match the current request/proposal fingerprints. Identical
slot sets with different rationale remain conflicting so no review history
is silently discarded. Resolve a conflict by providing its explicit decision.
"""
import argparse
import json
from pathlib import Path

from prepare import write_jsonl
from prompt_check import read_rows
from slot_review import apply,optional,queue
from local_probe import VOCAB


def merge(rows, sources, resolutions=None):
    resolutions=resolutions or {}
    choices={}
    for source in sources:
        apply(rows,source)
        for key,decision in source.items():
            normalized={**decision,"selected":[s for s in VOCAB if s in decision["selected"]]}
            options=choices.setdefault(key,[])
            if normalized not in options:
                options.append(normalized)
    conflict_keys={k for k,v in choices.items() if len(v)>1}
    if resolutions.keys()-conflict_keys:
        raise ValueError("resolution refers to a non-conflicting case")
    apply(rows,resolutions)
    result=[]
    conflicts=[]
    for row in rows:
        key=row["id"]
        options=choices.get(key,[])
        if key in resolutions:
            decision=resolutions[key]
            if not decision["reason"].strip():
                raise ValueError(f"{key}: conflict resolution needs a reason")
            result.append({**decision,"selected":[s for s in VOCAB if s in decision["selected"]]})
        elif len(options)==1:
            result.append(options[0])
        elif len(options)>1:
            conflicts.append({"id":key,"alternatives":options})
    return result,conflicts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("requests")
    p.add_argument("predictions")
    p.add_argument("decisions",nargs="+")
    p.add_argument("--resolve")
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    try:
        rows=queue(read_rows(args.requests),optional(args.predictions))
        merged,conflicts=merge(rows,[optional(path) for path in args.decisions],
                               optional(args.resolve) if args.resolve else None)
        args.output.mkdir()
        write_jsonl(args.output/"decisions.jsonl",merged)
        write_jsonl(args.output/"conflicts.jsonl",conflicts)
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"merged":len(merged),"unresolved_conflicts":[c["id"] for c in conflicts]}))
    return 1 if conflicts else 0


if __name__=="__main__":
    raise SystemExit(main())
