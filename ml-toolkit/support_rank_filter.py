"""Filter a full scored support index result before truncating to top-k.

This is an offline eligibility shortlist, not tenant authorization, real
index filtering, metadata extraction or score recalculation. Unknown scope
produces no shortlist. Only active documents in the explicitly requested
family, version and platform (including any-platform docs) remain.
"""
import argparse
import json
import math
from bm25_search import read


def filter_rankings(corpus,queries,rankings,k):
    if type(k) is not int or k<1:raise ValueError("positive k required")
    def indexed(rows):
        out={}
        for row in rows:
            key=row.get("id")
            if not isinstance(key,str) or not key.strip() or key in out:raise ValueError("unique IDs required")
            out[key]=row
        if not out:raise ValueError("empty input")
        return out
    docs,qs,rs=map(indexed,(corpus,queries,rankings))
    if set(qs)!=set(rs):raise ValueError("query/ranking IDs must match")
    for d in docs.values():
        if type(d.get("version")) is not int or d["version"]<1 or d.get("platform") not in ("desktop","mobile","any") or d.get("state") not in ("active","retired") or not isinstance(d.get("family"),str) or not d["family"].strip():
            raise ValueError("invalid source metadata")
    out=[]
    for qid,q in qs.items():
        p,v,f=q.get("platform"),q.get("version"),q.get("family")
        if p not in ("desktop","mobile",None) or (v is not None and (type(v) is not int or v<1)) or not isinstance(f,str) or not f.strip():
            raise ValueError("invalid request metadata")
        row=rs[qid];rank,score=row.get("ranked"),row.get("scores")
        if not isinstance(rank,list) or not isinstance(score,list) or len(rank)!=len(score) or any(not isinstance(d,str) or d not in docs for d in rank) or len(set(rank))!=len(rank) or any(type(s) not in (int,float) or not math.isfinite(s) for s in score):
            raise ValueError("known distinct ranked IDs and aligned finite scores required")
        selected=[];eligible=0
        if p is not None and v is not None:
            for key,s in zip(rank,score):
                d=docs[key]
                if d["state"]=="active" and d["family"]==f and d["version"]==v and d["platform"] in (p,"any"):
                    eligible+=1
                    if len(selected)<k:selected.append((key,s))
        out.append(dict(id=qid,ranked=[d for d,_ in selected],scores=[s for _,s in selected],
                        eligible_count=eligible,input_count=len(rank),missing_scope=p is None or v is None))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("corpus","queries","rankings"):p.add_argument(key)
    p.add_argument("--k",type=int,default=3);a=p.parse_args()
    try:rows=filter_rankings(read(a.corpus),read(a.queries),read(a.rankings),a.k)
    except (OSError,ValueError,TypeError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    for row in rows:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
