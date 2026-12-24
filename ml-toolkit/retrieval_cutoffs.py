"""Evaluate increasing retrieval cutoffs on the same labeled RU/KK cases.

Uses retrieval_demo's annotations and rankings; returns counts and case
transitions, not simulated model calls. Candidate list length is reported so
asking for k beyond saved ranks never implies additional retrieval.
"""
import argparse
import json
from pathlib import Path

from retrieval_demo import evaluate
from metrics_dashboard import render


def sweep(rows, ks):
    rows=list(rows)
    if not ks or any(type(k) is not int or k<1 for k in ks) or sorted(set(ks))!=list(ks):
        raise ValueError("cutoffs must be increasing distinct positive integers")
    previous=set()
    points=[]
    for k in ks:
        report=evaluate(rows,k)
        def summarize(scope):
            details=scope["details"]
            return dict(queries=len(details),any=sum(x["any_fact"] for x in details),
                        all=sum(x["all_facts"] for x in details),
                        macro_fact_coverage=scope["macro_fact_coverage"])
        full={d["id"] for d in report["overall"]["details"] if d["all_facts"]}
        points.append(dict(k=k,overall=summarize(report["overall"]),
                           by_language={lang:summarize(s) for lang,s in report["by_language"].items()},
                           newly_complete=sorted(full-previous),
                           shorter_than_k=sorted(r["id"] for r in rows if len(r["ranked"])<k)))
        previous=full
    return {"points":points}


def dashboard(report):
    values={}
    for row in report["points"]:
        k,s=row["k"],row["overall"]
        values[f"Hit@{k}"]={"numerator":s["any"],"denominator":s["queries"]}
        values[f"All facts@{k}"]={"numerator":s["all"],"denominator":s["queries"]}
    return render(values)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("output",type=Path)
    p.add_argument("--ks",type=int,nargs="+",default=[1,2,3])
    args=p.parse_args()
    try:
        with open(args.jsonl,encoding="utf-8") as f:
            result=sweep((json.loads(s) for s in f if s.strip()),args.ks)
        page=dashboard(result)
        args.output.mkdir()
        (args.output/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (args.output/"dashboard.html").write_text(page,encoding="utf-8")
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")


if __name__=="__main__":
    main()
