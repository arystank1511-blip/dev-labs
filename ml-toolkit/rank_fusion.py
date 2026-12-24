"""Fuse aligned retrieval rankings using reciprocal rank fusion (RRF).

Each input JSONL has id,ranked. Same query IDs required; duplicate document
IDs per ranking rejected. Scores use rank positions, not incomparable raw
similarity. No relevance labels needed for fusion; evaluate separately.
"""
import argparse
import json
from collections import defaultdict


def load(rows):
    result={}
    for r in rows:
        key,ranked=r.get("id"),r.get("ranked")
        if not isinstance(key,str) or not key.strip() or key in result:
            raise ValueError("unique query IDs required")
        if not isinstance(ranked,list) or any(not isinstance(d,str) or not d.strip() for d in ranked) or len(set(ranked))!=len(ranked):
            raise ValueError("ranked must contain unique document IDs")
        result[key]=ranked
    if not result: raise ValueError("empty rankings")
    return result


def fuse(inputs,k,constant=60):
    if type(k) is not int or k<1 or type(constant) is not int or constant<1 or len(inputs)<2:
        raise ValueError("k, rank constant and at least two runs required")
    runs=[load(x) for x in inputs]
    if any(r.keys()!=runs[0].keys() for r in runs[1:]):
        raise ValueError("query ID mismatch")
    out=[]
    for key in sorted(runs[0]):
        scores=defaultdict(float)
        for r in runs:
            for rank,doc in enumerate(r[key],1):
                scores[doc]+=1/(constant+rank)
        top=sorted(scores,key=lambda d:(-scores[d],d))[:k]
        out.append(dict(id=key,ranked=top,scores=[scores[d] for d in top]))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",nargs="+")
    p.add_argument("--k",type=int,default=3)
    p.add_argument("--constant",type=int,default=60)
    args=p.parse_args()
    try:
        runs=[]
        for path in args.inputs:
            with open(path,encoding="utf-8") as f:
                runs.append([json.loads(l) for l in f if l.strip()])
        result=fuse(runs,args.k,args.constant)
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")
    for row in result: print(json.dumps(row))


if __name__=="__main__":
    main()
