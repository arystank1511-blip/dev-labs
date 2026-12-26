"""Build a character-budgeted context without repeating overlapping chunks.

Source JSONL id,text; chunks id,doc_id,start,end,text; rankings id,ranked.
Validate exact source slices, then subtract previously included intervals
from each later chunk. Whole novel fragments fit or the candidate is skipped.
Offsets and excerpts are preserved. Context budget includes separators.
"""
import argparse
import json
from citation_audit import audit
from bm25_search import read


def novel(start,end,covered):
    pieces=[(start,end)]
    for a,b in covered:
        updated=[]
        for x,y in pieces:
            if b<=x or a>=y:updated.append((x,y));continue
            if x<a:updated.append((x,a))
            if b<y:updated.append((b,y))
        pieces=updated
    return pieces


def build(corpus,chunks,ranks,limit,separator="\n\n"):
    if type(limit) is not int or limit<1 or not isinstance(separator,str):raise ValueError("invalid context limit")
    corpus,chunks=list(corpus),list(chunks)
    checks=audit(corpus,[dict(id=c.get("id"),doc_id=c.get("doc_id"),start=c.get("start"),end=c.get("end"),quote=c.get("text")) for c in chunks])
    if checks["valid"]!=checks["citations"]:raise ValueError("source slice audit failed")
    source={r["id"]:r["text"] for r in corpus};index={r["id"]:r for r in chunks}
    result=[];seen=set()
    for row in ranks:
        key,rank=row.get("id"),row.get("ranked")
        if not isinstance(key,str) or not key.strip() or key in seen:raise ValueError("unique query IDs required")
        if not isinstance(rank,list) or any(not isinstance(x,str) or x not in index for x in rank) or len(rank)!=len(set(rank)):
            raise ValueError("distinct ranked known chunk IDs required")
        seen.add(key);covered={};fragments=[];skipped=[];used=0
        for item in rank:
            c=index[item];doc=c["doc_id"]
            parts=novel(c["start"],c["end"],covered.get(doc,[]))
            if not parts:skipped.append(dict(id=item,reason="already_covered"));continue
            cost=sum(b-a for a,b in parts)+len(separator)*(len(parts)-int(not fragments))
            if used+cost>limit:skipped.append(dict(id=item,reason="budget"));continue
            used+=cost
            covered.setdefault(doc,[]).extend(parts)
            for a,b in parts:fragments.append(dict(chunk_id=item,doc_id=doc,start=a,end=b,text=source[doc][a:b]))
        context=separator.join(f["text"] for f in fragments)
        result.append(dict(id=key,used_chars=used,limit=limit,context=context,fragments=fragments,skipped=skipped))
    if not result:raise ValueError("empty rankings")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for f in ("corpus","chunks","rankings"):p.add_argument(f)
    p.add_argument("--limit",type=int,required=True);a=p.parse_args()
    try:r=build(read(a.corpus),read(a.chunks),read(a.rankings),a.limit)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
