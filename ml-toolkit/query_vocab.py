"""Report lexical vocabulary coverage for word tokenization.

Corpus/query JSONL: id,text. For each query reports unique term counts,
out-of-vocabulary counts and coverage. Does not print terms or infer relevance.
Word tokenization uses the same NFKC/casefold implementation as BM25.
"""
import argparse
import json
from bm25_search import records,read


def inspect(corpus,queries):
    vocab={t for _,terms in records(corpus) for t in terms}
    if not vocab:raise ValueError("empty corpus vocabulary")
    result=[]
    for key,terms in records(queries):
        unique=set(terms)
        known=len(unique&vocab)
        result.append(dict(id=key,unique_terms=len(unique),in_vocabulary=known,
                           out_of_vocabulary=len(unique)-known,coverage=known/len(unique) if unique else None))
    if not result:raise ValueError("no queries")
    total=sum(r["unique_terms"] for r in result)
    known=sum(r["in_vocabulary"] for r in result)
    return dict(vocabulary_size=len(vocab),queries=len(result),micro_coverage=known/total if total else None,
                all_oov_queries=sum(r["unique_terms"]>0 and r["in_vocabulary"]==0 for r in result),
                no_term_queries=sum(r["unique_terms"]==0 for r in result),details=result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus");p.add_argument("queries")
    a=p.parse_args()
    try:r=inspect(read(a.corpus),read(a.queries))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
