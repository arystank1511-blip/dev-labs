"""One-command offline grounding lab using the saved pinned E5 capture.

Recomputes word/char3 and RRF retrieval, compares annotated grounding,
renders an interactive report, and runs manual partial/full reference
controls. Does not run model inference, claim entailment or change data.
"""
import argparse
import json
from pathlib import Path

from bm25_search import search,read
from rank_fusion import fuse
from compare_grounded_runs import compare
from grounding_dashboard import render
from answer_audit import audit
from reference_decisions import produce
from route_evidence import check
from support_coverage import evaluate


ROOT=Path(__file__).resolve().parent


def run(output,root=ROOT):
    output=Path(output);root=Path(root);fixture=root/"fixtures/grounding-ru-kk"
    corpus,queries,judgments,pairs=[read(fixture/n) for n in ("corpus.jsonl","queries.jsonl","judgments.jsonl","pairs.jsonl")]
    e5=read(root/"results/e5-2026-12-26/ground-dense.jsonl")
    word=search(corpus,queries,3)
    char3=search(corpus,queries,3,mode="char3")
    runs=dict(word=word,char3=char3,e5=e5,rrf=fuse([char3,e5],3))
    report=compare(corpus,judgments,runs,3,pairs)
    html=render(report)
    by={r["id"]:r["ranked"] for r in e5}
    gold=[dict(id=r["id"],facts=r["facts"],retrieved=by[r["id"]]) for r in judgments]
    oracle=produce(gold)
    oracle_audit=audit(gold,oracle)
    routes=check(read(fixture/"route-evidence.jsonl"),
                 [dict(r,ranked=by[r["id"]]) for r in read(fixture/"route-requests.jsonl")])
    course=next(r for r in judgments if r["id"]=="ru-course")
    partial=dict(course,retrieved=["ru-course-outcome","library"])
    full=dict(course,retrieved=["ru-course-outcome","ru-course-count","library"])
    controls=dict(kind="manual evidence controls, not ranking predictions",
                  partial=evaluate([partial]),full=evaluate([full]),
                  partial_oracle=produce([partial]),full_oracle=produce([full]))
    output.mkdir()
    def write_json(name,value):
        (output/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    write_json("comparison.json",report)
    write_json("reference-oracle-audit.json",dict(kind="annotation-derived oracle control, not model prediction",**oracle_audit))
    write_json("manual-partial-full-control.json",controls)
    write_json("structured-route-decisions.json",dict(kind="manual structured route facts, not model extraction",decisions=routes))
    (output/"dashboard.html").write_text(html,encoding="utf-8")
    for name,rows in runs.items():
        (output/f"{name}-rankings.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    return report,controls


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path);a=p.parse_args()
    try:report,_=run(a.output)
    except (OSError,ValueError,AttributeError,KeyError,TypeError) as e:p.exit(2,f"{e}\n")
    print(f"{report['runs']['e5']['hitk']}/{report['runs']['e5']['relevance_cases']} E5 retrieval hits @3 (saved capture); report saved.")


if __name__=="__main__":main()
