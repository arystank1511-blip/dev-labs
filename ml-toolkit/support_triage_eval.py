"""Evaluate support source relevance and policy disposition separately.

Compare raw top-k candidates with a metadata eligibility shortlist made from
the full captured ranking. Ticket metadata is manually supplied and may be
wrong; the optional perturbation is a control, not a classifier evaluation.
A correct disposition and action ID are required; no action is executed.
"""
import argparse
import json
from collections import Counter

from bm25_search import read
from support_rank_filter import filter_rankings
from support_policy import decide


def evaluate(corpus,queries,actions,rankings,k=3,eligible=False):
    if type(k) is not int or k<1:raise ValueError("positive k required")
    by_doc={r["id"]:r for r in corpus}
    if len(by_doc)!=len(corpus):raise ValueError("duplicate document IDs")
    rank=filter_rankings(corpus,queries,rankings,k) if eligible else rankings
    by_rank={r["id"]:r["ranked"][:k] for r in rank}
    if len(by_rank)!=len(rank) or len(by_rank)!=len(queries) or set(by_rank)!={q["id"] for q in queries}:
        raise ValueError("unique aligned request/ranking IDs required")
    result=decide(corpus,actions,[dict(q,ranked=by_rank[q["id"]]) for q in queries])
    rows=[]
    for q,r in zip(queries,result):
        gold=q.get("relevant")
        if not isinstance(gold,list) or any(i not in by_doc for i in gold) or len(set(gold))!=len(gold):
            raise ValueError("known distinct relevance IDs required")
        retrieved=by_rank[q["id"]]
        correct=(q["expected"],q["action"])==(r["decision"],r["action"])
        rows.append(dict(id=q["id"],language=q["language"],text=q["text"],expected=q["expected"],expected_action=q["action"],
                         ranked=retrieved,hit1=bool(set(gold)&set(retrieved[:1])) if gold else None,
                         hitk=bool(set(gold)&set(retrieved)) if gold else None,correct=correct,
                         decision=r["decision"],action=r["action"],description=r["description"],
                         evidence=r["evidence"],excluded=r["excluded"],executed=r["executed"]))
    known=[r for r in rows if r["hit1"] is not None]
    def summarize(part):
        return dict(cases=len(part),correct=sum(r["correct"] for r in part),
                    incorrect_recommendations=sum(not r["correct"] and r["action"] is not None for r in part),
                    unknown=sum(r["decision"]=="unknown" for r in part),clarify=sum(r["decision"]=="clarify" for r in part),
                    dispositions=dict(Counter(r["decision"] for r in part)))
    return dict(k=k,eligibility_shortlist=eligible,relevance_cases=len(known),
                hit1=sum(r["hit1"] for r in known),hitk=sum(r["hitk"] for r in known),
                no_relevance_cases=len(rows)-len(known),no_relevance_with_candidates=sum(bool(r["ranked"]) and r["hit1"] is None for r in rows),
                **summarize(rows),by_language={lang:summarize([r for r in rows if r["language"]==lang]) for lang in sorted({r["language"] for r in rows})},
                details=rows)


def metadata_control(corpus,queries,actions,rankings,k=3):
    """Hold original expected decision fixed while corrupting one scope field.

    Only the input metadata changes; it is a counterfactual, not new text.
    An explicit wrong platform can retrieve valid evidence for the wrong
    request, demonstrating why a policy needs reliable upstream metadata.
    """
    rows=[]
    for field,transform in (("platform",lambda v:"mobile" if v=="desktop" else "desktop"),
                            ("version",lambda v:v+1)):
        selected=[q for q in queries if q["relevant"] and q[field] is not None]
        if not selected:continue
        ids={q["id"] for q in selected}
        perturbed=[dict(q,**{field:transform(q[field])}) for q in selected]
        report=evaluate(corpus,perturbed,actions,[r for r in rankings if r["id"] in ids],k,True)
        rows.append(dict(field=field,cases=report["cases"],correct=report["correct"],
                         wrong_recommendations=report["incorrect_recommendations"],
                         details=[dict(id=r["id"],action=r["action"],expected_action=r["expected_action"],decision=r["decision"]) for r in report["details"]]))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("corpus","queries","actions","rankings"):p.add_argument(name)
    p.add_argument("--k",type=int,default=3);a=p.parse_args()
    try:
        c,q,a2,r=map(read,(a.corpus,a.queries,a.actions,a.rankings))
        report=dict(raw=evaluate(c,q,a2,r,a.k),filtered=evaluate(c,q,a2,r,a.k,True),
                    metadata_control=metadata_control(c,q,a2,r,a.k))
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
