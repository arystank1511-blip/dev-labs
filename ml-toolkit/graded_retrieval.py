"""Evaluate graded relevance nDCG@k from JSONL id,grades,ranked.

grades maps document IDs to integer relevance 0..5. Unjudged documents
count as zero and are reported, not assumed truly irrelevant. Uses gains
2**grade-1. Rejects all-zero gold because the ideal DCG would be undefined.
"""
import argparse
import json
import math


def evaluate(rows,k):
    if type(k) is not int or k<1:raise ValueError("positive k required")
    result=[];seen=set()
    for row in rows:
        key,grades,ranked=(row.get(x) for x in ("id","grades","ranked"))
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("unique query IDs required")
        if (not isinstance(grades,dict) or not grades or any(not d.strip() or type(v) is not int
             or not 0<=v<=5 for d,v in grades.items()) or not max(grades.values())):
            raise ValueError("grades must be 0..5 integer with a positive relevant item")
        if not isinstance(ranked,list) or any(not isinstance(x,str) or not x.strip() for x in ranked) or len(set(ranked))!=len(ranked):
            raise ValueError("unique ranked IDs required")
        seen.add(key)
        top=ranked[:k]
        def dcg(values):
            return sum((2**v-1)/math.log2(i+2) for i,v in enumerate(values))
        ideal=dcg(sorted(grades.values(),reverse=True)[:k])
        result.append(dict(id=key,ndcg=dcg([grades.get(d,0) for d in top])/ideal,
                           unjudged=sorted(d for d in top if d not in grades)))
    if not result:raise ValueError("empty queries")
    return dict(k=k,queries=len(result),macro_ndcg=sum(r["ndcg"] for r in result)/len(result),details=result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("--k",type=int,default=3)
    args=p.parse_args()
    try:
        with open(args.jsonl,encoding="utf-8") as f:
            r=evaluate((json.loads(l) for l in f if l.strip()),args.k)
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":
    main()
