"""Prepare source-backed context packets from saved ranked evidence chunks.

Corpus JSONL id,text; chunks id,doc_id,start,end,text; ranking id,ranked
(chunk IDs). Audit exact source offsets before packing within a character
budget. Output includes citation metadata for included items, no generated
answer or unsupported claim of semantic evidence. Rejects any invalid chunk.
"""
import argparse
import json
from bm25_search import read
from citation_audit import audit
from context_budget import pack


def build(corpus,chunks,rankings,limit):
    corpus,chunks,rankings=list(corpus),list(chunks),list(rankings)
    citations=[dict(id=c.get("id"),doc_id=c.get("doc_id"),start=c.get("start"),end=c.get("end"),quote=c.get("text"))
               for c in chunks]
    checked=audit(corpus,citations)
    if checked["valid"]!=checked["citations"]:
        invalid=[r["id"] for r in checked["details"] if not r["valid"]]
        raise ValueError(f"bad source citations: {invalid}")
    indexed={c["id"]:c for c in chunks}
    packed=pack(chunks,rankings,limit)
    result=[]
    for r in packed:
        evidence=[dict(chunk_id=c,doc_id=indexed[c]["doc_id"],start=indexed[c]["start"],
                       end=indexed[c]["end"],quote=indexed[c]["text"]) for c in r["included"]]
        result.append(dict(r,evidence=evidence))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for f in ("corpus","chunks","rankings"):p.add_argument(f)
    p.add_argument("--limit",type=int,required=True)
    a=p.parse_args()
    try:r=build(read(a.corpus),read(a.chunks),read(a.rankings),a.limit)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
