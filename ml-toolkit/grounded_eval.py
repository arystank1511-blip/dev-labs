"""Evaluate retrieval relevance separately from annotated claim grounding.

Corpus JSONL id,text; judgments JSONL id,relevant,facts (support_coverage
contract); rankings JSONL id,ranked. All references must exist in corpus.
A contradictory passage can be relevant to a question. A no-evidence case
is excluded from relevance denominators but included in grounding metrics.
"""
import argparse
import json
from support_coverage import evaluate as support


def evaluate(corpus,judgments,rankings,k):
    if type(k) is not int or k<1:raise ValueError("positive cutoff required")
    docs=set()
    for row in corpus:
        key,text=row.get("id"),row.get("text")
        if not isinstance(key,str) or not key.strip() or key in docs or not isinstance(text,str):
            raise ValueError("unique source IDs and source text required")
        docs.add(key)
    if not docs:raise ValueError("empty corpus")
    ranks={}
    def known(v):
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in docs for x in v) or len(v)!=len(set(v)):
            raise ValueError("distinct known source IDs required")
        return v
    for row in rankings:
        key=row.get("id")
        if not isinstance(key,str) or not key.strip() or key in ranks:raise ValueError("unique ranking IDs required")
        ranks[key]=known(row.get("ranked"))
    seen=set();ground=[];details=[]
    for row in judgments:
        key=row.get("id")
        if not isinstance(key,str) or not key.strip() or key in seen or key not in ranks:
            raise ValueError("judgment and ranking IDs must match uniquely")
        seen.add(key);gold=set(known(row.get("relevant")));rank=ranks[key][:k]
        facts=row.get("facts")
        if not isinstance(facts,dict) or not facts:raise ValueError("required claim annotations")
        for f in facts.values():
            if not isinstance(f,dict):raise ValueError("claim evidence map required")
            known(f.get("supports"));known(f.get("contradicts"))
        ground.append(dict(id=key,facts=facts,retrieved=rank))
        details.append(dict(id=key,ranked=rank,relevance_gold=sorted(gold),
                            hit1=bool(gold&set(rank[:1])) if gold else None,
                            hitk=bool(gold&set(rank)) if gold else None,
                            recall=len(gold&set(rank))/len(gold) if gold else None))
    if seen!=ranks.keys() or not seen:raise ValueError("judgment and ranking IDs must match")
    g=support(ground)
    by_id={r["id"]:r for r in g["details"]}
    for row in details:row["grounding"]=by_id[row["id"]]
    relevant=[r for r in details if r["relevance_gold"]]
    no_evidence=[r for r in details if not r["relevance_gold"]]
    return dict(k=k,queries=len(details),relevance_cases=len(relevant),
                hit1=sum(r["hit1"] for r in relevant),hitk=sum(r["hitk"] for r in relevant),
                mean_recall=sum(r["recall"] for r in relevant)/len(relevant) if relevant else None,
                no_relevance_cases=len(no_evidence),
                no_relevance_with_candidates=sum(bool(r["ranked"]) for r in no_evidence),
                grounding={k:v for k,v in g.items() if k!="details"},details=details)


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for f in ("corpus","judgments","rankings"):p.add_argument(f)
    p.add_argument("--k",type=int,default=3);a=p.parse_args()
    try:r=evaluate(read(a.corpus),read(a.judgments),read(a.rankings),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
