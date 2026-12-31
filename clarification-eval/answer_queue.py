"""Bind explicit user answers to a reviewed question set, rejecting stale replies.

Only manually reviewed cases enter the answer queue. A changed brief, model
proposal, or selected slot set invalidates the old answer fingerprint.
"""
import argparse
import hashlib
import json
from pathlib import Path

from prepare import write_jsonl
from prompt_check import read_rows
from resume_brief import handoff
from slot_review import apply,optional,queue
from triage_plan import build


def answer_fingerprint(review_fingerprint,selected):
    data=json.dumps([review_fingerprint,selected],separators=(",",":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def answer_queue(requests,predictions,decisions):
    initial=queue(requests,predictions)
    reviewed,pending=apply(initial,decisions)
    initial_map={r["id"]:r for r in initial}
    reviewed_map={r["id"]:r for r in reviewed}
    plan=build(requests,reviewed_map)
    rows=[]
    for row in plan["rows"]:
        key=row["id"]
        if key not in reviewed_map or not row["questions"]:
            continue
        source=initial_map[key]
        rows.append({"id":key,"brief":source["brief"],"language":source["language"],
                     "questions":row["questions"],
                     "fingerprint":answer_fingerprint(source["fingerprint"],reviewed_map[key]["predicted"])})
    return rows,reviewed_map,pending


def collect(requests,predictions,decisions,bound_answers):
    rows,reviewed,pending=answer_queue(requests,predictions,decisions)
    expected={r["id"]:r for r in rows}
    if bound_answers.keys()-expected.keys():
        raise ValueError("answer for unknown, unreviewed or no-question case")
    ordinary={}
    for key,record in bound_answers.items():
        if set(record)!={"id","fingerprint","answers"} or record["id"]!=key or record["fingerprint"]!=expected[key]["fingerprint"]:
            raise ValueError(f"{key}: stale or invalid answer binding")
        ordinary[key]={"id":key,"answers":record["answers"]}
    return handoff(requests,reviewed,ordinary),pending


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("requests")
    p.add_argument("predictions")
    p.add_argument("decisions")
    p.add_argument("--answers",help="Fingerprint-bound explicit answer JSONL")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    try:
        inputs=read_rows(args.requests),optional(args.predictions),optional(args.decisions)
        if args.answers:
            report,pending=collect(*inputs,optional(args.answers))
            with args.output.open("x",encoding="utf-8") as out:
                json.dump(report,out,ensure_ascii=False,indent=2)
                out.write("\n")
            return 1 if any(r["state"]!="ready_for_retriage" for r in report["rows"]) else 0
        rows,_,pending=answer_queue(*inputs)
        write_jsonl(args.output,rows)
        print(json.dumps({"questions_cases":len(rows),"unreviewed":pending}))
        return 1 if pending else 0
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
