"""Inspect a second triage against its exact prepared handoff.

Repeat requests for explicitly answered slots and newly requested slots
remain visible for a reviewer. Neither is automatically wrong or correct:
the user's response may not resolve the issue. Never authorize execution.
"""
import argparse
from collections import Counter
import json
from strict_json import loads
from pathlib import Path

from local_probe import VOCAB,load_prompts
from prompt_check import read_rows
from retriage_pack import pack
from slot_review import optional


def inspect(handoff,prompts,manifest,predictions):
    expected,expected_manifest=pack(handoff)
    expected_by_id={row["id"]:row["brief"] for row in expected}
    if (dict(prompts)!=expected_by_id or len(prompts)!=len(expected_by_id)
            or manifest!={r["id"]:r for r in expected_manifest}):
        raise ValueError("pack does not match current handoff")
    if predictions.keys()-expected_by_id.keys():
        raise ValueError("prediction for an excluded or unknown case")
    counts=Counter()
    rows=[]
    for row in expected_manifest:
        key=row["id"]
        if row["state"]!="ready_for_retriage":
            state="excluded_"+row["state"]
            repeats,new=[],[]
        elif key not in predictions:
            state="review_missing_prediction"
            repeats,new=[],[]
        else:
            slots=predictions[key].get("predicted")
            if not isinstance(slots,list) or any(slot not in VOCAB for slot in slots) or len(set(slots))!=len(slots):
                raise ValueError(f"{key}: invalid predicted slots")
            repeats=sorted(set(slots)&set(row["answered_slots"]))
            new=sorted(set(slots)-set(row["answered_slots"]))
            state="review_questions" if slots else "review_no_questions"
        counts[state]+=1
        rows.append({"id":key,"state":state,"repeated_answered_slots":repeats,"new_slots":new})
    return {"advisory_only":True,"counts":dict(counts),"rows":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("handoff",type=Path)
    p.add_argument("pack",type=Path)
    p.add_argument("predictions")
    args=p.parse_args()
    try:
        prompt_path=args.pack/"prompts.jsonl"
        prompts=load_prompts(prompt_path) if prompt_path.read_text(encoding="utf-8").strip() else []
        report=inspect(loads(args.handoff.read_text(encoding="utf-8")),prompts,
                       read_rows(args.pack/"manifest.jsonl"),optional(args.predictions))
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 1 if report["counts"].get("review_missing_prediction",0) else 0


if __name__=="__main__":
    raise SystemExit(main())
