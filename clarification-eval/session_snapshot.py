"""Build a complete local clarification workspace from explicit stage inputs.

No network or execution; pending reviews/answers remain pending. Generated
files are a portable local snapshot containing user-provided material.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from answer_form import render as answer_html
from answer_queue import answer_queue,collect
from retriage_pack import pack
from slot_review import apply,optional,queue
from slot_review_form import render as review_html
from prompt_check import read_rows


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8")


def jsonl(rows):
    return "".join(json.dumps(row,ensure_ascii=False)+"\n" for row in rows).encode("utf-8")


def snapshot(requests,predictions,decisions,answers):
    reviews=queue(requests,predictions)
    reviewed,pending=apply(reviews,decisions)
    questions,_,_=answer_queue(requests,predictions,decisions)
    handoff,_=collect(requests,predictions,decisions,answers)
    prompts,manifest=pack(handoff)
    languages={r["id"]:r["language"] for r in handoff["rows"]}
    states=Counter(r["state"] for r in handoff["rows"])
    summary={"advisory_only":True,"execution_authorized":False,"cases":len(reviews),
             "reviewed":len(reviewed),"pending_review":pending,"states":dict(states),
             "retriage_prompts":len(prompts)}
    content={
        "review-queue.jsonl":jsonl(reviews),
        "review.html":review_html({r["id"]:r for r in reviews}).encode("utf-8"),
        "reviewed-predictions.jsonl":jsonl(reviewed),
        "answer-queue.jsonl":jsonl(questions),
        "handoff.json":encoded(handoff),
        "retriage/prompts.jsonl":jsonl(prompts),
        "retriage/requests.jsonl":jsonl({**r,"language":languages[r["id"]]} for r in prompts),
        "retriage/manifest.jsonl":jsonl(manifest),
        "summary.json":encoded(summary),
    }
    if questions:
        content["answer.html"]=answer_html({r["id"]:r for r in questions}).encode("utf-8")
    # Digests detect accidental changes, not proof of identity or authorization.
    index={"format":"clarification-session-v1","files":{
        name:{"bytes":len(data),"sha256":sha(data)} for name,data in sorted(content.items())}}
    content["snapshot-manifest.json"]=encoded(index)
    return content,summary


def write_snapshot(output,content):
    output.mkdir()
    for filename,data in content.items():
        path=output/filename
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as out:
            out.write(data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("requests")
    p.add_argument("predictions")
    p.add_argument("--decisions")
    p.add_argument("--answers")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    try:
        content,summary=snapshot(read_rows(args.requests),optional(args.predictions),
                                 optional(args.decisions) if args.decisions else {},
                                 optional(args.answers) if args.answers else {})
        write_snapshot(args.output,content)
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    return 0 if summary["retriage_prompts"]==summary["cases"] else 1


if __name__=="__main__":
    raise SystemExit(main())
