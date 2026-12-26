"""Detect retrieval-score collisions on annotated contrastive query pairs.

Rankings JSONL: id,ranked,scores. Pairs JSONL: id,positive,negative
(query IDs with opposite support labels supplied by the dataset designer).
Ranks/scores are compared within the same method and cutoff, not across
methods. A collision is a diagnostic, not evidence that a model answered.
"""
import argparse
import json
import math


def report(ranks,pairs,k,tolerance=1e-9):
    if type(k) is not int or k<1 or type(tolerance) not in (int,float) or not math.isfinite(tolerance) or tolerance<0:
        raise ValueError("positive k and finite nonnegative tolerance required")
    index={}
    for r in ranks:
        key,ids,scores=r.get("id"),r.get("ranked"),r.get("scores")
        if not isinstance(key,str) or not key.strip() or key in index:
            raise ValueError("unique ranking query IDs required")
        if (not isinstance(ids,list) or any(not isinstance(x,str) or not x.strip() for x in ids)
                or len(ids)!=len(set(ids)) or not isinstance(scores,list) or len(ids)!=len(scores)
                or any(type(v) not in (float,int) or not math.isfinite(v) for v in scores)):
            raise ValueError("aligned unique IDs and finite scores required")
        index[key]=(ids[:k],scores[:k])
    seen=set();used=set();details=[]
    for row in pairs:
        key,a,b=(row.get(n) for n in ("id","positive","negative"))
        if (not isinstance(key,str) or not key.strip() or key in seen
                or not isinstance(a,str) or not isinstance(b,str) or a==b or a not in index or b not in index):
            raise ValueError("unique pair IDs and two distinct known query IDs required")
        if a in used or b in used: raise ValueError("each query may appear in only one contrastive pair")
        seen.add(key);used.update((a,b))
        ai,asc=index[a];bi,bsc=index[b]
        same_rank=ai==bi
        same_scores=same_rank and all(abs(x-y)<=tolerance for x,y in zip(asc,bsc))
        details.append(dict(id=key,positive=a,negative=b,both_empty=not(ai or bi),
                            same_ranking=same_rank,score_collision=same_scores,
                            positive_top=asc[0] if asc else None,negative_top=bsc[0] if bsc else None))
    if not details:raise ValueError("no pairs")
    return dict(k=k,pairs=len(details),same_rankings=sum(r["same_ranking"] for r in details),
                nonempty_collisions=sum(r["score_collision"] and not r["both_empty"] for r in details),
                both_empty=sum(r["both_empty"] for r in details),details=details)


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rankings");p.add_argument("pairs");p.add_argument("--k",type=int,default=3)
    a=p.parse_args()
    try:r=report(read(a.rankings),read(a.pairs),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
