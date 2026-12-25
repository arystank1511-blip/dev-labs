"""Offline lexical BM25 baseline for text retrieval.

Corpus JSONL: id,text. Queries JSONL: id,text. Outputs JSONL of id,ranked,
scores. NFKC + casefold word tokenization; no stemming or language guess.
Optional within-word character trigrams help inflected forms, with no
cross-word grams. Only positive matches are returned, tied by document ID. No model calls.
"""
import argparse
from collections import Counter
import json
import math
import re
import unicodedata


def tokenize(s):
    return re.findall(r"\w+",unicodedata.normalize("NFKC",s).casefold())


def chargrams(s):
    # Boundary markers prevent treating an interior substring as a whole word.
    words=tokenize(s)
    return [w[i:i+3] for word in words for w in ["^"+word+"$"]
            for i in range(len(w)-2)]


def records(rows, tokenizer=tokenize):
    seen=set()
    for r in rows:
        if not isinstance(r,dict):
            raise ValueError("object row required")
        key,text=r.get("id"),r.get("text")
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(text,str) or not text.strip():
            raise ValueError("unique nonempty IDs and text required")
        seen.add(key)
        yield key,tokenizer(text)


def search(corpus,queries,k,k1=1.2,b=.75,mode="word"):
    if mode not in ("word","char3"): raise ValueError("unknown tokenizer mode")
    tokenizer=tokenize if mode=="word" else chargrams
    if type(k) is not int or k<1 or not math.isfinite(k1) or k1<=0 or not 0<=b<=1:
        raise ValueError("invalid search parameters")
    docs=[(key,Counter(tokens),len(tokens)) for key,tokens in records(corpus,tokenizer)]
    if not docs or not sum(d[2] for d in docs):
        raise ValueError("empty tokenized corpus")
    n=len(docs)
    df=Counter(word for _,counts,_ in docs for word in counts)
    avg=sum(d[2] for d in docs)/n
    result=[]
    for key,tokens in records(queries,tokenizer):
        terms=set(tokens)
        scored=[]
        for doc,counts,length in docs:
            score=0.0
            for term in sorted(terms & counts.keys()):
                f=counts[term]
                idf=math.log1p((n-df[term]+.5)/(df[term]+.5))
                score+=idf*f*(k1+1)/(f+k1*(1-b+b*length/avg))
            if score>0: scored.append((doc,score))
        top=sorted(scored,key=lambda x:(-x[1],x[0]))[:k]
        result.append(dict(id=key,ranked=[d for d,_ in top],scores=[s for _,s in top]))
    if not result:
        raise ValueError("no queries")
    return result


def read(path):
    with open(path,encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus")
    p.add_argument("queries")
    p.add_argument("--k",type=int,default=3)
    p.add_argument("--mode",choices=("word","char3"),default="word")
    args=p.parse_args()
    try:
        result=search(read(args.corpus),read(args.queries),args.k,mode=args.mode)
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")
    for row in result: print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":
    main()
