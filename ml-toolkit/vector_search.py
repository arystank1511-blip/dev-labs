"""Deterministic cosine retrieval over saved document and query vectors.

Input JSONL id,vector. Requires same finite nonzero vector dimensionality
across captures; normalizes locally and returns top k with stable ID tie
breaks, including negative scores. No encoder/network calls.
"""
import argparse
import json
import math


def vectors(rows,dimension=None):
    out={}
    for row in rows:
        key,v=row.get("id"),row.get("vector")
        if not isinstance(key,str) or not key.strip() or key in out:
            raise ValueError("unique nonempty IDs required")
        if not isinstance(v,list) or not v or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):
            raise ValueError("nonempty finite numeric vectors required")
        if dimension is None:dimension=len(v)
        if len(v)!=dimension:raise ValueError("vector dimension mismatch")
        # Stable scaling avoids under-/overflow on finite values.
        scale=max(abs(x) for x in v)
        if scale==0:raise ValueError("zero vector")
        values=[x/scale for x in v]
        length=math.sqrt(math.fsum(x*x for x in values))
        out[key]=[x/length for x in values]
    if not out:raise ValueError("empty vectors")
    return out,dimension


def search(corpus,queries,k):
    if type(k) is not int or k<1:raise ValueError("positive k required")
    docs,dimension=vectors(corpus);qs,_=vectors(queries,dimension)
    results=[]
    for key,q in qs.items():
        scores=[(d,max(-1.,min(1.,math.fsum(x*y for x,y in zip(q,v))))) for d,v in docs.items()]
        top=sorted(scores,key=lambda p:(-p[1],p[0]))[:k]
        results.append(dict(id=key,ranked=[d for d,_ in top],scores=[s for _,s in top]))
    return results


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus");p.add_argument("queries")
    p.add_argument("--k",type=int,default=3);a=p.parse_args()
    try:r=search(read(a.corpus),read(a.queries),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
