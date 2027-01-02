"""Create a portable second-round review bundle from a validated handoff/pack."""
import argparse
import json
from pathlib import Path

from local_probe import load_prompts
from prepare import write_jsonl
from retriage_review import inspect
from slot_review import optional,queue
from slot_review_form import render
from prompt_check import read_rows
from strict_json import loads


def bundle(handoff,prompts,manifest,requests,predictions):
    report=inspect(handoff,prompts,manifest,predictions)
    language={r["id"]:r["language"] for r in handoff["rows"]}
    expected={key:{"id":key,"brief":brief,"language":language[key]} for key,brief in prompts}
    if requests!=expected:
        raise ValueError("request metadata does not match re-triage pack")
    rows=queue(requests,predictions) if requests else []
    # No automatically selected reviews: only model proposals in the queue.
    return rows,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("handoff",type=Path)
    p.add_argument("pack",type=Path)
    p.add_argument("predictions")
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        path=args.pack/"prompts.jsonl"
        prompts=load_prompts(path) if path.read_text(encoding="utf-8").strip() else []
        rows,report=bundle(loads(args.handoff.read_text(encoding="utf-8")),prompts,
                           read_rows(args.pack/"manifest.jsonl"),optional(args.pack/"requests.jsonl"),
                           optional(args.predictions))
        html=render({r["id"]:r for r in rows}) if rows else None
        args.output.mkdir()
        write_jsonl(args.output/"review-queue.jsonl",rows)
        (args.output/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if html:
            (args.output/"review.html").write_text(html,encoding="utf-8")
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"queued":len(rows),"states":report["counts"]},ensure_ascii=False))
    return 1 if report["counts"].get("review_missing_prediction",0) else 0


if __name__=="__main__":
    raise SystemExit(main())
