"""Create a self-contained retrieval report from labeled, synthetic or authorized data.

JSONL rows: id, language (ru or kk), facts (fact -> alternative evidence IDs),
ranked (ordered evidence IDs). Reuses retrieval metrics, fact coverage and
dashboard; writes to a new output folder only. No model or network call.
"""
import argparse
import json
from pathlib import Path

from evidence_coverage import evaluate as coverage
from retrieval_metrics import evaluate as retrieval
from metrics_dashboard import render


def evaluate(rows, k=3):
    if type(k) is not int or k < 1:
        raise ValueError("k must be positive")
    rows=list(rows)
    if not rows:
        raise ValueError("no rows")
    ids=set()
    for row in rows:
        if not isinstance(row,dict) or row.get("language") not in ("ru","kk"):
            raise ValueError("each row must be an object with language ru or kk")
        key=row.get("id")
        if not isinstance(key,str) or not key.strip() or key in ids:
            raise ValueError("unique nonempty IDs required")
        ids.add(key)
        if not isinstance(row.get("ranked"),list):
            raise ValueError("ranked list required")
    def summarize(group):
        # Validate fact annotations before building the unique union.
        facts_at_k=[dict(id=r["id"],facts=r.get("facts"),retrieved=r["ranked"][:k]) for r in group]
        fact_report=coverage(facts_at_k)
        rankings=[dict(id=r["id"],gold=sorted({e for ids in r["facts"].values() for e in ids}),
                       ranked=r["ranked"]) for r in group]
        top= retrieval(rankings,k)
        first= retrieval(rankings,1)
        return dict(queries=len(group),hit_at_1=first["macro"]["hit"],hit_at_k=top["macro"]["hit"],
                    recall_at_k=top["macro"]["recall"],all_facts_at_k=fact_report["all_facts_rate"],
                    macro_fact_coverage=fact_report["macro_fact_coverage"],
                    details=fact_report["details"])
    return dict(k=k,overall=summarize(rows),by_language={
        lang:summarize(group) for lang in ("ru","kk")
        if (group:=[r for r in rows if r["language"]==lang])})


def dashboard(report):
    data={}
    k=report["k"]
    for name,scope in [("Overall",report["overall"]),*report["by_language"].items()]:
        data[f"{name} | queries"]=scope["queries"]
        data[f"{name} | Hit@{k}"]=scope["hit_at_k"]
        data[f"{name} | All facts@{k}"]=scope["all_facts_at_k"]
    return render(data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("output",type=Path)
    p.add_argument("--k",type=int,default=3)
    args=p.parse_args()
    try:
        with open(args.jsonl,encoding="utf-8") as f:
            report=evaluate((json.loads(line) for line in f if line.strip()),args.k)
        page=dashboard(report)
        args.output.mkdir()
        (args.output/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (args.output/"dashboard.html").write_text(page,encoding="utf-8")
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")


if __name__=="__main__":
    main()
