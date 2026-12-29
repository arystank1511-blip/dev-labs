"""Prepare a structured re-triage handoff after explicit user responses.

A checklist is advisory. Completed responses are inputs for re-triage, not
proof that the underlying task can proceed. Never fill absent responses or
rewrite the original brief. Keep value, delegation and placeholder distinct.
"""
import argparse
import json

from prompt_check import read_rows
from triage_plan import build


def handoff(requests, predictions, answers):
    if answers.keys() - requests.keys():
        raise ValueError("unknown answer IDs")
    plan = build(requests, predictions)
    rows=[]
    for item in plan["rows"]:
        key=item["id"]
        requested={q["slot"] for q in item["questions"]}
        given=answers[key].get("answers") if key in answers else {}
        if not isinstance(given,dict) or given.keys() - requested:
            raise ValueError(f"{key}: answers must refer only to requested slots")
        for slot, response in given.items():
            if not isinstance(response,dict):
                raise ValueError(f"{key}/{slot}: response must be an object")
            kind=response.get("kind")
            if kind == "delegated" and set(response)=={"kind"}:
                continue
            if (kind in ("value","placeholder") and set(response)=={"kind","value"}
                    and isinstance(response["value"],str) and response["value"].strip()):
                continue
            raise ValueError(f"{key}/{slot}: invalid response kind or missing value")
        missing=sorted(requested - given.keys())
        state=("review_missing_prediction" if item["status"]=="review_missing_prediction" else
               "waiting_for_answers" if missing else "ready_for_retriage")
        rows.append({"id":key,"language":item["language"],"original_brief":requests[key]["brief"],
                     "user_responses":given,"missing_slots":missing,"state":state})
    return {"retriage_required":True,"rows":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("requests","predictions","answers"):
        p.add_argument(name)
    args=p.parse_args()
    from pathlib import Path
    def optional(path):
        return read_rows(path) if Path(path).read_text(encoding="utf-8").strip() else {}
    try:
        report=handoff(read_rows(args.requests),optional(args.predictions),optional(args.answers))
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return 0 if all(r["state"]=="ready_for_retriage" for r in report["rows"]) else 1


if __name__=="__main__":
    raise SystemExit(main())
