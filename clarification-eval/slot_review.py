"""Build a review queue and validate explicit human slot decisions.

A missing prediction and an explicit empty prediction remain distinct.
Reviews carry a fingerprint of the brief and proposed slots; stale decisions
cannot be reused after the input changes. No model result is auto-approved.
"""
import argparse
import hashlib
import json
from pathlib import Path

from local_probe import VOCAB
from prompt_check import read_rows
from triage_plan import build


def fingerprint(case_id, brief, language, proposed):
    encoded=json.dumps([case_id,brief,language,proposed],ensure_ascii=False,
                       separators=(",",":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def queue(requests,predictions):
    plan=build(requests,predictions)
    rows=[]
    for r in plan["rows"]:
        key=r["id"]
        proposed=[q["slot"] for q in r["questions"]] if key in predictions else None
        brief=requests[key]["brief"]
        rows.append({"id":key,"brief":brief,"language":r["language"],"proposed":proposed,
                     "fingerprint":fingerprint(key,brief,r["language"],proposed)})
    return rows


def apply(rows, decisions):
    expected={row["id"]:row for row in rows}
    if not expected or len(expected)!=len(rows) or decisions.keys()-expected.keys():
        raise ValueError("unknown or duplicate review IDs")
    reviewed=[]
    pending=[]
    for key,row in expected.items():
        if key not in decisions:
            pending.append(key)
            continue
        review=decisions[key]
        if (set(review)!={"id","fingerprint","selected","reason"} or
                review["id"]!=key or review["fingerprint"]!=row["fingerprint"]):
            raise ValueError(f"{key}: invalid or stale review")
        selected,reason=review["selected"],review["reason"]
        if (not isinstance(selected,list) or any(s not in VOCAB for s in selected)
                or len(set(selected))!=len(selected) or not isinstance(reason,str)):
            raise ValueError(f"{key}: invalid reviewed slots or reason")
        selected=[slot for slot in VOCAB if slot in selected]
        if selected!=row["proposed"] and not reason.strip():
            raise ValueError(f"{key}: changed or missing proposal needs an explicit reason")
        reviewed.append({"id":key,"predicted":selected})
    return reviewed,pending


def optional(path):
    return read_rows(path) if Path(path).read_text(encoding="utf-8").strip() else {}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("requests")
    p.add_argument("predictions")
    p.add_argument("--decisions",help="Explicit human decision JSONL")
    p.add_argument("--output",type=Path,required=True,help="New output JSONL, refuses overwrite")
    args=p.parse_args()
    try:
        rows=queue(read_rows(args.requests),optional(args.predictions))
        output=rows
        pending=[]
        if args.decisions:
            output,pending=apply(rows,optional(args.decisions))
        with args.output.open("x",encoding="utf-8") as out:
            for row in output:
                out.write(json.dumps(row,ensure_ascii=False)+"\n")
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"written":len(output),"pending_ids":pending},ensure_ascii=False))
    return 1 if pending else 0


if __name__=="__main__":
    raise SystemExit(main())
