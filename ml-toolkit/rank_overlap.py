"""Measure stability of two candidate rankings, without relevance labels.

Each JSONL input: id, ranked (unique document IDs in descending rank).
Reports exact top-1 agreement, Jaccard@k and prefix overlap averaged over
depths 1..k. Both-empty ranks are reported separately with undefined overlap.
"""
import argparse
import json


def index(rows):
    result={}
    for r in rows:
        key,rank=r.get("id"),r.get("ranked")
        if not isinstance(key,str) or not key.strip() or key in result:
            raise ValueError("unique query IDs required")
        if not isinstance(rank,list) or any(not isinstance(d,str) or not d.strip() for d in rank) or len(rank)!=len(set(rank)):
            raise ValueError("unique ranked document IDs required")
        result[key]=rank
    if not result:raise ValueError("empty rows")
    return result


def compare(a,b,k):
    if type(k) is not int or k<1:raise ValueError("positive cutoff required")
    a,b=index(a),index(b)
    if a.keys()!=b.keys():raise ValueError("query IDs must match")
    details=[]
    for key,x in a.items():
        y=b[key]
        xx,yy=set(x[:k]),set(y[:k])
        if not (xx or yy):
            details.append(dict(id=key,both_empty=True,top1=None,jaccard=None,prefix_overlap=None))
            continue
        depth=min(k,max(len(x),len(y)))
        overlaps=[len(set(x[:i])&set(y[:i]))/i for i in range(1,depth+1)]
        details.append(dict(id=key,both_empty=False,top1=int(bool(x and y and x[0]==y[0])),
                            jaccard=len(xx&yy)/len(xx|yy),prefix_overlap=sum(overlaps)/depth))
    valid=[r for r in details if not r["both_empty"]]
    return dict(k=k,queries=len(details),both_empty=len(details)-len(valid),compared=len(valid),
                macro={m:sum(r[m] for r in valid)/len(valid) if valid else None
                       for m in ("top1","jaccard","prefix_overlap")},details=details)


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference");p.add_argument("candidate");p.add_argument("--k",type=int,default=3)
    a=p.parse_args()
    try:r=compare(read(a.reference),read(a.candidate),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
