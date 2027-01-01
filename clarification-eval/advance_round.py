"""Advance complete second-round handoffs without nesting or silently replacing answers.

Repeated slots may have explicit new values. Changed earlier responses
require an explicit correction record with reason; incomplete cases remain
excluded and retain their earlier data in the report. Never execute a task.
"""
import argparse
import json
from strict_json import loads
from pathlib import Path

from retriage_pack import pack
from slot_review import optional


def advance(previous,current,corrections):
    prompts,_=pack(previous)
    pack(current)  # Validate all second-round states and explicit response shapes.
    expected={r["id"]:r["brief"] for r in prompts}
    prior={r["id"]:r for r in previous["rows"]}
    new={r["id"]:r for r in current["rows"]}
    if not expected or expected.keys()!=new.keys():
        raise ValueError("second round must cover exactly the previously packed cases")
    changed={}
    for key,row in new.items():
        prev=prior[key]
        if row["original_brief"]!=expected[key] or row["language"]!=prev["language"]:
            raise ValueError(f"{key}: second-round brief or language does not match pack")
        if row["state"]=="ready_for_retriage":
            changed[key]={slot for slot,value in row["user_responses"].items()
                          if slot in prev["user_responses"] and prev["user_responses"][slot]!=value}
    required={key for key,slots in changed.items() if slots}
    if corrections.keys()!=required:
        raise ValueError(f"explicit correction records must match changed repeated slots: {sorted(required)}")
    for key,correction in corrections.items():
        if (set(correction)!={"id","slots","reason"} or correction["id"]!=key or
                not isinstance(correction["slots"],list) or len(set(correction["slots"]))!=len(correction["slots"]) or
                set(correction["slots"])!=changed[key] or not isinstance(correction["reason"],str) or
                not correction["reason"].strip()):
            raise ValueError(f"{key}: invalid correction record")
    next_rows=[]
    history=[]
    for key,prev in prior.items():
        row=new.get(key)
        if row is None or row["state"]!="ready_for_retriage":
            history.append({"id":key,"state":"excluded",
                            "previous_state":prev["state"],
                            "current_state":row["state"] if row else None,
                            "previous_responses":prev["user_responses"],
                            "current_responses":row["user_responses"] if row else {},
                            "current_missing_slots":row["missing_slots"] if row else prev["missing_slots"]})
            continue
        active={**prev["user_responses"],**row["user_responses"]}
        history.append({"id":key,"state":"advanced","previous_responses":prev["user_responses"],
                        "current_responses":row["user_responses"],
                        "correction":corrections.get(key)})
        next_rows.append({"id":key,"language":prev["language"],"original_brief":prev["original_brief"],
                          "user_responses":active,"missing_slots":[],"state":"ready_for_retriage"})
    next_handoff={"retriage_required":True,"rows":next_rows} if next_rows else None
    if next_handoff:
        pack(next_handoff)
    return {"advisory_only":True,"next_handoff":next_handoff,"history":history}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous",type=Path)
    p.add_argument("current",type=Path)
    p.add_argument("--corrections")
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    try:
        result=advance(loads(args.previous.read_text(encoding="utf-8")),
                       loads(args.current.read_text(encoding="utf-8")),
                       optional(args.corrections) if args.corrections else {})
        args.output.mkdir()
        if result["next_handoff"]:
            (args.output/"handoff.json").write_text(json.dumps(result["next_handoff"],ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (args.output/"history.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    count=len((result["next_handoff"] or {}).get("rows",[]))
    print(json.dumps({"advanced":count,"excluded":len(result["history"])-count}))
    return 1 if count!=len(result["history"]) else 0


if __name__=="__main__":
    raise SystemExit(main())
