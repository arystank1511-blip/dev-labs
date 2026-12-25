"""Compare word and character-trigram BM25 on aligned bilingual query cases.

Corpus id,text; queries id,text,language,kind,group; gold id,gold. An empty
gold list denotes intentionally unsupported questions, not unlabeled data.
Reports hits at 1 and k on answerable cases; reports positive candidate
presence for unsupported cases separately, never as delivered answers.
All query metadata and labels are excluded from retrieval input.
"""
import argparse
import json

from bm25_search import search,read
from corpus_contract import audit


def compare(corpus,queries,gold,k=3):
    corpus,queries,gold=list(corpus),list(queries),list(gold)
    contract=audit(corpus,queries,gold)
    if not contract["valid"]:raise ValueError("corpus/gold contract failed")
    g={r["id"]:set(r["gold"]) for r in gold}
    labels_by_group={}
    for q in queries:
        if any(not isinstance(q.get(f),str) or not q[f].strip()
               for f in ("language","kind","group")):
            raise ValueError("query language, kind and group required")
        if (q["kind"]=="unsupported")!= (not g[q["id"]]):
            raise ValueError("unsupported kind must match empty gold")
        prior=labels_by_group.setdefault(q["group"],g[q["id"]])
        if prior!=g[q["id"]]:raise ValueError("group gold labels differ")
    # No labels or grouping metadata enter the retriever.
    texts=[dict(id=q["id"],text=q["text"]) for q in queries]
    ranks={m:{r["id"]:r for r in search(corpus,texts,k,mode=m)} for m in ("word","char3")}
    details=[]
    for q in queries:
        key=q["id"];gold_ids=g[key]
        row=dict(id=key,text=q["text"],language=q["language"],kind=q["kind"],group=q["group"],
                 gold=sorted(gold_ids),modes={})
        for name,rank in ranks.items():
            r=rank[key];candidates=r["ranked"]
            row["modes"][name]=dict(ranked=candidates,scores=r["scores"],
                                     hit1=bool(gold_ids.intersection(candidates[:1])) if gold_ids else None,
                                     hitk=bool(gold_ids.intersection(candidates)) if gold_ids else None)
        details.append(row)
    def summary(rows,mode):
        answerable=[r for r in rows if r["gold"]]
        unsupported=[r for r in rows if not r["gold"]]
        group={}
        for r in answerable:group.setdefault(r["group"],[]).append(r["modes"][mode]["hitk"])
        return dict(answerable=len(answerable),hit1=sum(r["modes"][mode]["hit1"] for r in answerable),
                    hitk=sum(r["modes"][mode]["hitk"] for r in answerable),
                    supported_groups=len(group),all_variants_hit=sum(all(v) for v in group.values()),
                    unsupported=len(unsupported),
                    unsupported_with_candidates=sum(bool(r["modes"][mode]["ranked"]) for r in unsupported))
    slices={}
    for field in ("language","kind"):
        slices[field]={v:{m:summary([r for r in details if r[field]==v],m) for m in ranks}
                       for v in sorted({r[field] for r in details})}
    return dict(k=k,queries=len(details),overall={m:summary(details,m) for m in ranks},slices=slices,details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("corpus","queries","gold"):p.add_argument(field)
    p.add_argument("--k",type=int,default=3)
    args=p.parse_args()
    try:r=compare(read(args.corpus),read(args.queries),read(args.gold),args.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
