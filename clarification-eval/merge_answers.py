"""Combine partial fingerprint-bound answer files without silent overwrites."""
import argparse
from pathlib import Path
import json

from answer_queue import collect
from prepare import write_jsonl
from prompt_check import read_rows
from slot_review import optional


def merge(requests,predictions,decisions,sources,resolutions=None):
    resolutions=resolutions or {}
    options={}
    fps={}
    for source in sources:
        collect(requests,predictions,decisions,source)
        for key,row in source.items():
            fps[key]=row["fingerprint"]
            for slot,value in row["answers"].items():
                values=options.setdefault((key,slot),[])
                if value not in values:
                    values.append(value)
    collect(requests,predictions,decisions,resolutions)
    selected={(key,slot):value for key,row in resolutions.items() for slot,value in row["answers"].items()}
    conflicting={key for key,values in options.items() if len(values)>1}
    if selected.keys()-conflicting:
        raise ValueError("resolution refers to an answer without conflicting values")
    result={}
    conflicts=[]
    for (key,slot),values in sorted(options.items()):
        item=selected.get((key,slot),values[0] if len(values)==1 else None)
        if item is None:
            conflicts.append({"id":key,"slot":slot,"fingerprint":fps[key],"alternatives":values})
        else:
            row=result.setdefault(key,{"id":key,"fingerprint":fps[key],"answers":{}})
            row["answers"][slot]=item
    # Group unresolved slots per case so JSONL remains indexable by unique ID.
    grouped={}
    for conflict in conflicts:
        row=grouped.setdefault(conflict["id"],{"id":conflict["id"],"fingerprint":conflict["fingerprint"],"conflicts":{}})
        row["conflicts"][conflict["slot"]]=conflict["alternatives"]
    rows=list(result.values())
    collect(requests,predictions,decisions,{r["id"]:r for r in rows})
    return rows,list(grouped.values())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("requests")
    p.add_argument("predictions")
    p.add_argument("decisions")
    p.add_argument("answers",nargs="+")
    p.add_argument("--resolve",help="Explicit user-resolved answer values with matching fingerprints")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    try:
        rows,conflicts=merge(read_rows(args.requests),optional(args.predictions),optional(args.decisions),
                             [optional(path) for path in args.answers],optional(args.resolve) if args.resolve else {})
        args.output.mkdir()
        write_jsonl(args.output/"answers.jsonl",rows)
        write_jsonl(args.output/"conflicts.jsonl",conflicts)
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"merged_cases":len(rows),"unresolved_cases":[r["id"] for r in conflicts]}))
    return 1 if conflicts else 0


if __name__=="__main__":
    raise SystemExit(main())
