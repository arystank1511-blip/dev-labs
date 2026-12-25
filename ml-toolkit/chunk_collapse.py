"""Collapse ranked chunk IDs to ranked document IDs, preserving best evidence.

Chunk map JSONL: id,doc_id,start,end. Ranking JSONL: id,ranked (chunk IDs).
The first occurrence of a document wins, not the number of similar chunks.
Returns top unique documents and their best-ranked chunk offsets.
"""
import argparse
import json


def collapse(chunks,rankings,k):
    if type(k) is not int or k<1:raise ValueError("positive k required")
    mapping={}
    for c in chunks:
        key,doc,start,end=(c.get(f) for f in ("id","doc_id","start","end"))
        if not isinstance(key,str) or not key.strip() or key in mapping or not isinstance(doc,str) or not doc.strip():
            raise ValueError("unique chunk IDs and document IDs required")
        if type(start) is not int or type(end) is not int or not 0<=start<end:
            raise ValueError("positive half-open chunk offsets required")
        mapping[key]=dict(chunk_id=key,doc_id=doc,start=start,end=end)
    if not mapping:raise ValueError("empty map")
    out=[];seen=set()
    for r in rankings:
        key,rank=r.get("id"),r.get("ranked")
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("unique query IDs required")
        if not isinstance(rank,list) or any(not isinstance(x,str) or x not in mapping for x in rank) or len(rank)!=len(set(rank)):
            raise ValueError("ranked chunks must be distinct known IDs")
        seen.add(key);evidence=[];documents=set()
        for i,c in enumerate(rank,1):
            m=mapping[c]
            if m["doc_id"] not in documents:
                documents.add(m["doc_id"])
                evidence.append(dict(m,chunk_rank=i))
            if len(evidence)==k:break
        out.append(dict(id=key,ranked=[e["doc_id"] for e in evidence],evidence=evidence))
    if not out:raise ValueError("no rankings")
    return out


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("chunks");p.add_argument("rankings");p.add_argument("--k",type=int,default=3)
    a=p.parse_args()
    try:r=collapse(read(a.chunks),read(a.rankings),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
