"""Find cross-split near-duplicate text candidates with token-trigram Jaccard.

CSV: id,split,text. Reports pair IDs and overlap score, not text. Quadratic
comparison is deliberately capped at 1000 rows. It is lexical, not semantic;
shorter than three tokens uses the complete token sequence as one shingle.
"""
import argparse
import csv
import itertools
import json
import re
import unicodedata


def shingles(text):
    words = re.findall(r"\w+",unicodedata.normalize("NFKC",text).casefold())
    if not words:
        raise ValueError("text must contain at least one word")
    return {tuple(words)} if len(words)<3 else set(zip(words,words[1:],words[2:]))


def audit(rows, threshold):
    if not 0<threshold<=1:
        raise ValueError("threshold must be in (0,1]")
    data,seen=[],set()
    for r in rows:
        key,split,text=(r.get(k) for k in ("id","split","text"))
        if not all(isinstance(x,str) and x.strip() for x in (key,split,text)) or key in seen:
            raise ValueError("unique ID, split and text required")
        if len(data)>=1000:
            raise ValueError("1000-row limit; sample or use an indexed shingle search")
        seen.add(key)
        data.append((key,split,shingles(text)))
    if not data:
        raise ValueError("empty dataset")
    findings=[]
    comparisons=0
    for (a,sa,wa),(b,sb,wb) in itertools.combinations(sorted(data,key=lambda x:x[0]),2):
        if sa==sb:
            continue
        comparisons+=1
        similarity=len(wa&wb)/len(wa|wb)
        if similarity>=threshold:
            findings.append(dict(ids=[a,b],splits=[sa,sb],jaccard=similarity))
    return dict(rows=len(data),comparisons=comparisons,threshold=threshold,
                candidates=len(findings),pairs=findings)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--threshold",type=float,default=.5)
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            result=audit(csv.DictReader(f),args.threshold)
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return int(bool(result["candidates"]))


if __name__=="__main__":
    raise SystemExit(main())
