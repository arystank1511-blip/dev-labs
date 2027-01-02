"""Replay paired re-triage captures and build an ungraded reviewer packet."""
import argparse
import json
from pathlib import Path

from prepare import write_jsonl
from prompt_check import read_rows
from retriage_contrast import prepare
from retriage_eval import compare
from retriage_pack import pack
from retriage_bundle import bundle
from slot_capture_audit import audit
from slot_review import optional
from slot_review_form import render


def replay(gold,plain_trace,plain_predictions,structured_trace,structured_predictions):
    plain,structured=prepare(gold)
    ids=[row["id"] for row in plain]
    left=audit(ids,plain_trace,plain_predictions)
    right=audit(ids,structured_trace,structured_predictions)
    handoff={"retriage_required":True,"rows":[
        {"id":key,"language":row["language"],"original_brief":row["original_brief"],
         "user_responses":row["responses"],"missing_slots":[],"state":"ready_for_retriage"} for key,row in gold.items()
    ]}
    prompts,manifest=pack(handoff)
    if prompts!=structured:
        raise ValueError("structured input drift")
    requests={row["id"]:{**row,"language":gold[row["id"]]["language"]} for row in prompts}
    review_rows,review_report=bundle(handoff,[(r["id"],r["brief"]) for r in prompts],
                                     {r["id"]:r for r in manifest},requests,structured_predictions)
    complete=left["complete"] and right["complete"]
    report={"complete_comparison":complete,"plain_capture":left,"structured_capture":right,
            "comparison":compare(gold,plain_predictions,structured_predictions) if complete else None,
            "review_advisory_only":True,"human_ratings_present":False}
    return report,review_rows,review_report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gold")
    p.add_argument("plain",type=Path)
    p.add_argument("structured",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        args_data=[]
        for path in (args.plain,args.structured):
            args_data.extend([read_rows(path/"trace.jsonl"),optional(path/"predictions.jsonl")])
        report,review_rows,review_report=replay(read_rows(args.gold),*args_data)
        html=render({r["id"]:r for r in review_rows})
        args.output.mkdir()
        for name,value in (("comparison.json",report),("review-report.json",review_report)):
            (args.output/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        write_jsonl(args.output/"review-queue.jsonl",review_rows)
        (args.output/"review.html").write_text(html,encoding="utf-8")
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"complete_comparison":report["complete_comparison"],"review_cases":len(review_rows),
                      "human_ratings_present":False}))
    return 0 if report["complete_comparison"] else 1


if __name__=="__main__":
    raise SystemExit(main())
