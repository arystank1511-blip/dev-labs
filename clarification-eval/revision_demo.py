"""One-command fictional revision and snapshot-integrity walkthrough."""
import argparse
import json
from pathlib import Path

from answer_queue import answer_queue
from carry_reviews import carry
from prepare import write_jsonl
from session_snapshot import snapshot,write_snapshot
from slot_review import queue
from snapshot_audit import audit


def index(rows):
    return {r["id"]:r for r in rows}


def demo(out):
    out.mkdir()
    # Handwritten examples only; no actual user or model inputs.
    requests=index([
        {"id":"fictional-stable","language":"ru","brief":"Составь маршрут в моём городе."},
        {"id":"fictional-brief-edited","language":"kk","brief":"Менің қаламда маршрут жаса."},
        {"id":"fictional-proposal-edited","language":"ru","brief":"Составь маршрут в моём городе."},
        {"id":"fictional-removed","language":"ru","brief":"Составь маршрут в моём городе."},
    ])
    predictions={key:{"id":key,"predicted":["city"]} for key in requests}
    decisions={r["id"]:{"id":r["id"],"fingerprint":r["fingerprint"],"selected":["city"],"reason":""}
               for r in queue(requests,predictions)}
    questions=answer_queue(requests,predictions,decisions)[0]
    answers={r["id"]:{"id":r["id"],"fingerprint":r["fingerprint"],
                      "answers":{"city":{"kind":"value","value":"Астана"}}} for r in questions}
    old_files,old_summary=snapshot(requests,predictions,decisions,answers)
    write_snapshot(out/"before",old_files)
    new_requests={
        "fictional-stable":requests["fictional-stable"],
        "fictional-brief-edited":{**requests["fictional-brief-edited"],"brief":"Алматыда маршрут жаса."},
        "fictional-proposal-edited":requests["fictional-proposal-edited"],
        "fictional-added":{"id":"fictional-added","language":"kk","brief":"Менің файлымды қорытындыла."},
    }
    new_predictions={
        "fictional-stable":predictions["fictional-stable"],
        "fictional-brief-edited":predictions["fictional-brief-edited"],
        "fictional-proposal-edited":{"id":"fictional-proposal-edited","predicted":["budget","city"]},
    }
    carried_reviews,carried_answers,migration=carry(requests,predictions,decisions,answers,new_requests,new_predictions)
    new_files,new_summary=snapshot(new_requests,new_predictions,index(carried_reviews),index(carried_answers))
    write_snapshot(out/"after",new_files)
    for name,rows in (
        ("old-requests.jsonl",requests.values()),("old-mock-predictions.jsonl",predictions.values()),
        ("old-mock-decisions.jsonl",decisions.values()),("old-mock-answers.jsonl",answers.values()),
        ("new-requests.jsonl",new_requests.values()),("new-mock-predictions.jsonl",new_predictions.values()),
        ("carried-mock-decisions.jsonl",carried_reviews),("carried-mock-answers.jsonl",carried_answers),
    ):
        write_jsonl(out/name,rows)
    summary={"fictional_controls_only":True,"execution_authorized":False,
             "before":old_summary,"after":new_summary,"migration":migration,
             "before_audit":audit(out/"before"),"after_audit":audit(out/"after")}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.txt").write_text(
        "FICTIONAL CONTROL ONLY. Requests, model proposals, reviews and answers are handwritten. "
        "No actual model or human evaluation was run. One unchanged reviewed case carries forward; "
        "edited brief/proposal and removed case are quarantined. The new case remains unreviewed. "
        "Open after/review.html to inspect the revised queue. No task is executed or authorized.\n",
        encoding="utf-8")
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        print(json.dumps(demo(args.output),ensure_ascii=False,indent=2))
    except (OSError,ValueError) as exc:
        p.exit(2,f"{exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
