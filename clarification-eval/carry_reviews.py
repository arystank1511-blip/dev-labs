"""Carry explicit reviews and bound answers across an edited request batch safely.

Only unchanged fingerprints carry forward. Changed or removed cases remain
in the old source files and appear in the quarantine report; no rebinding.
"""
import argparse
import json
from pathlib import Path

from answer_queue import collect
from prepare import write_jsonl
from prompt_check import read_rows
from slot_review import optional,queue


def carry(old_requests,old_predictions,decisions,answers,new_requests,new_predictions):
    collect(old_requests,old_predictions,decisions,answers)
    old={r["id"]:r for r in queue(old_requests,old_predictions)}
    new={r["id"]:r for r in queue(new_requests,new_predictions)}
    retained={}
    quarantined=[]
    for key,decision in decisions.items():
        if key not in new:
            reason="request_removed"
        elif old[key]["fingerprint"]!=new[key]["fingerprint"]:
            changes=[field for field in ("brief","language","proposed") if old[key][field]!=new[key][field]]
            reason="changed_"+",".join(changes)
        else:
            retained[key]=decision
            continue
        quarantined.append({"id":key,"reason":reason,"had_review":True,"had_answers":key in answers})
    new_answers={key:answer for key,answer in answers.items() if key in retained}
    # Validate copied bindings against the new current inputs too.
    collect(new_requests,new_predictions,retained,new_answers)
    pending=[key for key in new_requests if key not in retained]
    report={"carried_reviews":len(retained),"carried_answer_cases":len(new_answers),
            "pending_review":pending,"quarantined":quarantined,
            "added_request_ids":[key for key in new if key not in old],
            "removed_request_ids":[key for key in old if key not in new],
            "advisory_only":True}
    return list(retained.values()),list(new_answers.values()),report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("old_requests","old_predictions","old_decisions","old_answers","new_requests","new_predictions"):
        p.add_argument(name)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    try:
        reviews,answers,report=carry(read_rows(args.old_requests),optional(args.old_predictions),
                                     optional(args.old_decisions),optional(args.old_answers),
                                     read_rows(args.new_requests),optional(args.new_predictions))
        args.output.mkdir()
        write_jsonl(args.output/"decisions.jsonl",reviews)
        write_jsonl(args.output/"answers.jsonl",answers)
        (args.output/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(report,ensure_ascii=False))
    return 1 if report["pending_review"] or report["quarantined"] else 0


if __name__=="__main__":
    raise SystemExit(main())
