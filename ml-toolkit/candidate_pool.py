"""Build a reproducible blind annotation queue from aligned ranked captures.

Each capture JSONL: id,ranked. Pool up to k candidates per query from each
capture, deduplicate query/document pairs, shuffle with a seed, separate
review queue and provenance. No fabricated relevance labels; an annotator
must inspect the original query and source document.
"""
import argparse
import json
from pathlib import Path
import random


def index(rows):
    out={}
    for r in rows:
        q,rank=r.get("id"),r.get("ranked")
        if not isinstance(q,str) or not q.strip() or q in out:raise ValueError("unique query IDs required")
        if not isinstance(rank,list) or any(not isinstance(d,str) or not d.strip() for d in rank) or len(rank)!=len(set(rank)):
            raise ValueError("unique document IDs required")
        out[q]=rank
    if not out:raise ValueError("empty capture")
    return out


def pool(captures,k,seed):
    if type(k) is not int or k<1 or type(seed) is not int or len(captures)<2:
        raise ValueError("positive k, integer seed and at least two captures required")
    indexed=[index(c) for c in captures]
    if any(c.keys()!=indexed[0].keys() for c in indexed[1:]):raise ValueError("query IDs must match")
    pairs={}
    for i,data in enumerate(indexed):
        for q,rank in data.items():
            for j,d in enumerate(rank[:k],1):pairs.setdefault((q,d),[]).append(dict(capture=i,rank=j))
    order=sorted(pairs)
    random.Random(seed).shuffle(order)
    queue=[];provenance=[]
    for i,(q,d) in enumerate(order,1):
        item_id=f"pair-{i:05d}"
        queue.append(dict(item_id=item_id,query_id=q,document_id=d))
        provenance.append(dict(item_id=item_id,occurrences=pairs[(q,d)]))
    return queue,provenance


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path);p.add_argument("captures",nargs="+")
    p.add_argument("--k",type=int,default=3);p.add_argument("--seed",type=int,default=17)
    a=p.parse_args()
    try:
        q,prov=pool([read(c) for c in a.captures],a.k,a.seed)
        a.output.mkdir()
        for name,rows in (("queue.jsonl",q),("provenance.jsonl",prov)):
            (a.output/name).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")


if __name__=="__main__":main()
