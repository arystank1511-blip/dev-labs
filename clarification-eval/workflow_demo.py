"""Run the complete review/re-triage workflow on clearly fictional data."""
import argparse
import json
from pathlib import Path

from prepare import write_jsonl
from slot_review import queue,apply
from slot_review_form import render
from triage_plan import build
from resume_brief import handoff
from retriage_pack import pack
from retriage_review import inspect


def indexed(rows):
    return {r["id"]:r for r in rows}


def demo(out):
    out.mkdir()
    # Handwritten controls, NOT model captures, real reviews or user responses.
    requests=indexed([
        {"id":"fictional-budget","language":"ru","brief":"Подбери три ноутбука. Мой точный лимит ещё не указан."},
        {"id":"fictional-source","language":"kk","brief":"Менің сауалнамамды қорытындыла. Файл тіркелмеген."},
        {"id":"fictional-allowed","language":"ru","brief":"Составь шаблон письма, оставь [имя]."},
        {"id":"fictional-unreviewed","language":"kk","brief":"Қалама серуендеу жоспарын жаса."},
    ])
    predictions=indexed([
        {"id":"fictional-budget","predicted":["city"]},
        {"id":"fictional-allowed","predicted":[]},
    ])
    review_rows=queue(requests,predictions)
    proposals=indexed(review_rows)
    decisions=indexed([
        {"id":"fictional-budget","fingerprint":proposals["fictional-budget"]["fingerprint"],
         "selected":["budget"],"reason":"Fictional reviewer: city is not required; budget is."},
        {"id":"fictional-source","fingerprint":proposals["fictional-source"]["fingerprint"],
         "selected":["source"],"reason":"Fictional reviewer: missing prediction, actual source required."},
        {"id":"fictional-allowed","fingerprint":proposals["fictional-allowed"]["fingerprint"],
         "selected":[],"reason":""},
    ])
    reviewed,pending=apply(review_rows,decisions)
    reviewed_map=indexed(reviewed)
    answers=indexed([{"id":"fictional-budget","answers":{"budget":{"kind":"value","value":"300000 KZT"}}}])
    structured=handoff(requests,reviewed_map,answers)
    prompts,manifest=pack(structured)
    next_predictions=indexed([
        {"id":"fictional-budget","predicted":["budget","format"]},
        {"id":"fictional-allowed","predicted":[]},
    ])
    second=inspect(structured,[(r["id"],r["brief"]) for r in prompts],indexed(manifest),next_predictions)
    next_requests={r["id"]:{**r,"language":requests[r["id"]]["language"]} for r in prompts}
    second_queue=queue(next_requests,next_predictions)
    for filename,rows in (
        ("01-requests.jsonl",requests.values()),("02-initial-mock-predictions.jsonl",predictions.values()),
        ("03-review-queue.jsonl",review_rows),("04-mock-decisions.jsonl",decisions.values()),
        ("05-reviewed-predictions.jsonl",reviewed),("06-mock-user-answers.jsonl",answers.values()),
        ("07-retriage-prompts.jsonl",prompts),("08-retriage-manifest.jsonl",manifest),
        ("09-mock-second-predictions.jsonl",next_predictions.values()),("10-second-review-queue.jsonl",second_queue),
    ):
        write_jsonl(out/filename,rows)
    for name,report in (("advisory-checklist.json",build(requests,reviewed_map)),
                        ("structured-handoff.json",structured),("second-review.json",second)):
        (out/name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"first-review.html").write_text(render(proposals),encoding="utf-8")
    (out/"second-review.html").write_text(render(indexed(second_queue)),encoding="utf-8")
    summary={"fictional_controls_only":True,"requests":len(requests),"first_reviewed":len(reviewed),
             "first_pending":pending,"retriage_ready":len(prompts),"second_review_states":second["counts"],
             "execution_authorized":False}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.txt").write_text(
        "FICTIONAL WORKFLOW CONTROL ONLY. The predictions, review decisions and user responses are handwritten "
        "examples, not model output or real review. Open first-review.html or second-review.html to try the "
        "portable interface; every case starts unconfirmed. See summary.json and second-review.json. "
        "The second triage has a repeated budget slot and a new format slot, not authorization to execute.\n",
        encoding="utf-8")
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        summary=demo(args.output)
    except (OSError,ValueError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=="__main__":
    raise SystemExit(main())
