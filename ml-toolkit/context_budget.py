"""Pack ranked evidence into a bounded text context without truncating chunks.

Corpus JSONL: id,text. Rankings JSONL: id,ranked. Characters are Python
Unicode code points, not model tokens. Accounts for a separator between
included items, tries later candidates if one is too large, reports omissions.
"""
import argparse
import json


def pack(corpus,rankings,limit,separator="\n\n"):
    if type(limit) is not int or limit<1 or not isinstance(separator,str):raise ValueError("invalid budget")
    docs={}
    for r in corpus:
        key,text=r.get("id"),r.get("text")
        if not isinstance(key,str) or not key.strip() or key in docs or not isinstance(text,str) or not text.strip():
            raise ValueError("unique source IDs and nonempty text required")
        docs[key]=text
    if not docs:raise ValueError("empty corpus")
    results=[];seen=set()
    for r in rankings:
        key,rank=r.get("id"),r.get("ranked")
        if not isinstance(key,str) or not key.strip() or key in seen:raise ValueError("unique query IDs required")
        if not isinstance(rank,list) or any(not isinstance(x,str) or x not in docs for x in rank) or len(rank)!=len(set(rank)):
            raise ValueError("distinct known candidate IDs required")
        seen.add(key);included=[];skipped=[];used=0
        for doc in rank:
            cost=len(docs[doc])+(len(separator) if included else 0)
            if used+cost<=limit:
                included.append(doc);used+=cost
            else:skipped.append(doc)
        results.append(dict(id=key,included=included,skipped=skipped,used_chars=used,limit_chars=limit,
                            context=separator.join(docs[d] for d in included)))
    if not results:raise ValueError("no rankings")
    return results


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus");p.add_argument("rankings");p.add_argument("--limit",type=int,required=True)
    a=p.parse_args()
    try:r=pack(read(a.corpus),read(a.rankings),a.limit)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
