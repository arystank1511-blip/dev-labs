"""Validate retrieval corpus, query and gold files before evaluation.

Corpus/query JSONL: id,text. Gold JSONL: id,gold (document IDs, empty only
for intentionally unsupported queries). Reports orphaned/missing labels,
unknown gold documents and exact normalized text duplicates in queries
without printing source text. Invalid row shapes raise ValueError.
"""
import argparse
from collections import defaultdict
import json
import unicodedata


def index_text(rows):
    out={}
    for r in rows:
        key,text=r.get("id"),r.get("text")
        if not isinstance(key,str) or not key.strip() or key in out or not isinstance(text,str) or not text.strip():
            raise ValueError("unique nonempty IDs and text required")
        out[key]=text
    if not out:raise ValueError("empty text file")
    return out


def audit(corpus,queries,gold):
    docs,qs=index_text(corpus),index_text(queries)
    labels={}
    for r in gold:
        key,ids=r.get("id"),r.get("gold")
        if not isinstance(key,str) or not key.strip() or key in labels:
            raise ValueError("unique gold query IDs required")
        if not isinstance(ids,list) or any(not isinstance(x,str) or not x.strip() for x in ids) or len(ids)!=len(set(ids)):
            raise ValueError("gold must contain distinct nonempty doc IDs")
        labels[key]=ids
    duplicate=defaultdict(list)
    for key,text in qs.items():
        normalized=" ".join(unicodedata.normalize("NFKC",text).casefold().split())
        duplicate[normalized].append(key)
    missing=sorted(qs.keys()-labels.keys())
    orphan=sorted(labels.keys()-qs.keys())
    unknown={k:sorted(set(v)-docs.keys()) for k,v in labels.items() if set(v)-docs.keys()}
    return dict(documents=len(docs),queries=len(qs),labels=len(labels),valid=not(missing or orphan or unknown),
                missing_gold=missing,orphan_gold=orphan,unknown_documents=unknown,
                unsupported=sum(not v for k,v in labels.items() if k in qs),
                duplicate_query_groups=sorted(sorted(v) for v in duplicate.values() if len(v)>1))


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("corpus","queries","gold"):p.add_argument(name)
    a=p.parse_args()
    try:r=audit(read(a.corpus),read(a.queries),read(a.gold))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return int(not r["valid"])


if __name__=="__main__":raise SystemExit(main())
