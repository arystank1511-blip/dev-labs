"""Verify quoted citations against exact Unicode source offsets.

Corpus JSONL: id,text. Citations JSONL: id,doc_id,start,end,quote.
Reports per-citation validity, missing documents, bounds, exact mismatch.
Exact matching does not prove that a citation entails a generated claim.
"""
import argparse
import json


def audit(corpus,citations):
    docs={}
    for r in corpus:
        key,text=r.get("id"),r.get("text")
        if not isinstance(key,str) or not key.strip() or key in docs or not isinstance(text,str):
            raise ValueError("unique document IDs and string source text required")
        docs[key]=text
    if not docs:raise ValueError("empty corpus")
    seen=set();results=[]
    for r in citations:
        key,doc,start,end,quote=(r.get(k) for k in ("id","doc_id","start","end","quote"))
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("unique citation IDs required")
        if not isinstance(doc,str) or not doc.strip() or not isinstance(quote,str) or not quote.strip():
            raise ValueError("citation must name source and nonblank quote")
        if type(start) is not int or type(end) is not int:
            raise ValueError("integer Unicode offsets required")
        seen.add(key)
        if doc not in docs:reason="missing_document"
        elif not 0<=start<end<=len(docs[doc]):reason="invalid_bounds"
        elif docs[doc][start:end]!=quote:reason="quote_mismatch"
        else:reason=None
        results.append(dict(id=key,valid=reason is None,reason=reason))
    if not results:raise ValueError("empty citations")
    return dict(citations=len(results),valid=sum(r["valid"] for r in results),details=results)


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus");p.add_argument("citations")
    a=p.parse_args()
    try:r=audit(read(a.corpus),read(a.citations))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))
    return int(r["valid"]!=r["citations"])


if __name__=="__main__":raise SystemExit(main())
