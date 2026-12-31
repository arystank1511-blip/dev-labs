"""Replay a fictional multi-round correction workflow, no inference or real answers."""
import argparse
import json
from pathlib import Path

from advance_round import advance
from answer_form import render
from answer_queue import answer_queue,collect
from merge_answers import merge as merge_answers
from merge_reviews import merge as merge_reviews
from prepare import write_jsonl
from retriage_pack import pack
from slot_review import queue


def index(rows):
    return {r["id"]:r for r in rows}


def demo(out):
    out.mkdir()
    req=index([
        {"id":"fictional-route","language":"ru","brief":"Составь маршрут в моём городе с точным бюджетом."},
        {"id":"fictional-source","language":"kk","brief":"Менің нақты файлымды қорытындыла."},
    ])
    key="fictional-route"
    pred={key:{"id":key,"predicted":["city"]}}
    initial=queue(req,pred)
    fp=initial[0]["fingerprint"]
    def decision(slots,reason):
        return {key:{"id":key,"fingerprint":fp,"selected":slots,"reason":reason}}
    first=decision(["city"],"")
    second=decision(["budget","city"],"Fictional reviewer: budget also required")
    resolution=decision(["budget","city"],"Fictional resolution: inspect both original constraints")
    _,review_conflict=merge_reviews(initial,[first,second])
    merged,_=merge_reviews(initial,[first,second],resolution)
    reviewed=index(merged)
    answer_rows,_,pending=answer_queue(req,pred,reviewed)
    answer_fp=answer_rows[0]["fingerprint"]
    def bound(answers):
        return {key:{"id":key,"fingerprint":answer_fp,"answers":answers}}
    a=bound({"city":{"kind":"value","value":"Астана"}})
    b=bound({"city":{"kind":"value","value":"Алматы"},"budget":{"kind":"delegated"}})
    unmerged,answer_conflict=merge_answers(req,pred,reviewed,[a,b])
    unresolved_handoff,_=collect(req,pred,reviewed,index(unmerged))
    answer_resolution=bound({"city":{"kind":"value","value":"Астана"}})
    merged_answers,_=merge_answers(req,pred,reviewed,[a,b],answer_resolution)
    previous,_=collect(req,pred,reviewed,index(merged_answers))
    prompts,manifest=pack(previous)
    next_requests={key:{**prompts[0],"language":"ru"}}
    next_predictions={key:{"id":key,"predicted":["city"]}}
    next_row=queue(next_requests,next_predictions)[0]
    next_decision={key:{"id":key,"fingerprint":next_row["fingerprint"],"selected":["city"],"reason":""}}
    next_answer_rows,_,_=answer_queue(next_requests,next_predictions,next_decision)
    next_answers={key:{"id":key,"fingerprint":next_answer_rows[0]["fingerprint"],
                       "answers":{"city":{"kind":"value","value":"Алматы"}}}}
    current,_=collect(next_requests,next_predictions,next_decision,next_answers)
    corrections={key:{"id":key,"slots":["city"],"reason":"Fictional user explicitly revised destination"}}
    advanced=advance(previous,current,corrections)
    for filename,rows in (
        ("requests.jsonl",req.values()),("mock-predictions.jsonl",pred.values()),
        ("mock-review-first.jsonl",first.values()),("mock-review-second.jsonl",second.values()),
        ("mock-review-resolution.jsonl",resolution.values()),("review-conflicts.jsonl",review_conflict),
        ("mock-merged-decisions.jsonl",merged),("answer-queue.jsonl",answer_rows),
        ("mock-answers-first.jsonl",a.values()),("mock-answers-second.jsonl",b.values()),
        ("mock-answer-resolution.jsonl",answer_resolution.values()),("answer-conflicts.jsonl",answer_conflict),
        ("mock-merged-answers.jsonl",merged_answers),("retriage-prompts.jsonl",prompts),
        ("retriage-manifest.jsonl",manifest),("mock-second-decisions.jsonl",next_decision.values()),
        ("mock-second-answers.jsonl",next_answers.values()),("mock-corrections.jsonl",corrections.values()),
    ):
        write_jsonl(out/filename,rows)
    for name,value in (("unresolved-handoff.json",unresolved_handoff),("first-handoff.json",previous),
                       ("second-handoff.json",current),("advance-history.json",advanced),
                       ("next-handoff.json",advanced["next_handoff"])):
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"answer-form.html").write_text(render(index(answer_rows)),encoding="utf-8")
    summary={"fictional_controls_only":True,"review_conflicts":len(review_conflict),
             "answer_conflicts":len(answer_conflict),"pending_review":pending,
             "advanced":len(advanced["next_handoff"]["rows"]),
             "excluded":len(advanced["history"])-len(advanced["next_handoff"]["rows"]),
             "execution_authorized":False}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.txt").write_text("FICTIONAL, HANDWRITTEN CONTROL ONLY. No model inference or real user/reviewer input. "
                   "The conflicting reviewer/answer records, resolutions and corrected city demonstrate transport validation. "
                   "Open answer-form.html to try the blank form. No task execution is authorized.\n",encoding="utf-8")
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
