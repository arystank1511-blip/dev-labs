"""Compare whole-document BM25 against overlapping chunks on identical gold.

Corpus/query/gold JSONL (id,text / id,gold). Chunk candidates map to source
document IDs, duplicates collapse before final k. The chunk candidate limit
is explicit, because too many chunks from one document can crowd out others.
"""
import argparse
import json
from bm25_search import search,read
from text_chunks import chunk
from chunk_collapse import collapse
from ranking_join import join
from retrieval_metrics import evaluate


def compare(corpus,queries,gold,k,size,overlap,candidate_k):
    if type(k) is not int or type(candidate_k) is not int or not 1<=k<=candidate_k:
        raise ValueError("require 1 <= k <= candidate_k")
    corpus,queries,gold=list(corpus),list(queries),list(gold)
    docs=search(corpus,queries,k)
    chunks=list(chunk(corpus,size,overlap))
    chunk_ranks=search(chunks,queries,candidate_k)
    collapsed=collapse(chunks,chunk_ranks,k)
    return dict(k=k,candidate_k=candidate_k,chunk_size=size,overlap=overlap,source_documents=len(corpus),
                indexed_chunks=len(chunks),
                whole=evaluate(join(gold,docs),k),chunked=evaluate(join(gold,collapsed),k),
                document_rankings=docs,chunk_document_rankings=collapsed,
                short_candidate_lists=sum(len(r["ranked"])<k for r in collapsed))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for f in ("corpus","queries","gold"):p.add_argument(f)
    p.add_argument("--k",type=int,default=3);p.add_argument("--size",type=int,default=20)
    p.add_argument("--overlap",type=int,default=5);p.add_argument("--candidate-k",type=int,default=20)
    a=p.parse_args()
    try:r=compare(read(a.corpus),read(a.queries),read(a.gold),a.k,a.size,a.overlap,a.candidate_k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
