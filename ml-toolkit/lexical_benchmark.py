"""Run a reproducible offline BM25 baseline with separate gold annotations.

Takes corpus/query id,text JSONL and gold id,gold JSONL. Candidate generation
sees only text and IDs; joins labels afterward. Outputs rankings, metrics,
and portable HTML in a new directory. No learned embeddings or paid API.
"""
import argparse
import json
from pathlib import Path

from bm25_search import search,read
from ranking_join import join
from retrieval_metrics import evaluate
from metrics_dashboard import render


def run(corpus,queries,gold,k):
    ranks=search(corpus,queries,k)
    report=evaluate(join(gold,ranks),k)
    return ranks,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("corpus","queries","gold"):
        p.add_argument(field)
    p.add_argument("output",type=Path)
    p.add_argument("--k",type=int,default=3)
    args=p.parse_args()
    try:
        rankings,report=run(read(args.corpus),read(args.queries),read(args.gold),args.k)
        page=render({"Queries":report["queries"],
                      f"Hit@{args.k}":{"numerator":sum(r["hit"] for r in report["details"]),
                                       "denominator":report["queries"]},
                      f"Recall@{args.k}":report["macro"]["recall"],
                      f"MRR@{args.k}":report["macro"]["reciprocal_rank"]})
        args.output.mkdir()
        (args.output/"rankings.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rankings),encoding="utf-8")
        (args.output/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (args.output/"dashboard.html").write_text(page,encoding="utf-8")
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")


if __name__=="__main__":
    main()
