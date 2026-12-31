"""Offline ASR word and code-point error rates over aligned transcript pairs.

JSONL id,language,reference,hypothesis (strings). Default NFKC, casefold,
Unicode punctuation-to-space, whitespace collapse; --literal preserves
case and punctuation while folding whitespace. CER excludes spaces and
counts Unicode code points, not grapheme clusters. Empty references have
undefined per-case rates; insertions still count in corpus numerators.
Edit ties prefer substitution, then deletion, then insertion.
"""
import argparse
from collections import defaultdict
import json
import unicodedata
from bm25_search import read


def normalize(text,literal=False):
    if not isinstance(text,str):raise ValueError("transcript must be string")
    if not literal:
        text=unicodedata.normalize("NFKC",text).casefold()
        text="".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    return " ".join(text.split())


def edits(reference,hypothesis):
    if (len(reference)+1)*(len(hypothesis)+1)>2_000_000:
        raise ValueError("transcript pair exceeds edit computation budget")
    # Cells encode (distance, substitutions, deletions, insertions).
    previous=[(i,0,0,i) for i in range(len(hypothesis)+1)]
    for i,a in enumerate(reference,1):
        current=[(i,0,i,0)]
        for j,b in enumerate(hypothesis,1):
            if a==b:best=previous[j-1]
            else:
                s=previous[j-1];d=previous[j];ins=current[j-1]
                options=[(s[0]+1,s[1]+1,s[2],s[3]),
                         (d[0]+1,d[1],d[2]+1,d[3]),
                         (ins[0]+1,ins[1],ins[2],ins[3]+1)]
                best=min(options,key=lambda x:x[0])
            current.append(best)
        previous=current
    distance,s,d,i=previous[-1]
    n=len(reference)
    return dict(reference_units=n,substitutions=s,deletions=d,insertions=i,
                errors=distance,error_rate=distance/n if n else None)


def summarize(rows):
    result={}
    for kind in ("word","character"):
        counts={key:sum(r[kind][key] for r in rows)
                for key in ("reference_units","substitutions","deletions","insertions","errors")}
        counts["error_rate"]=counts["errors"]/counts["reference_units"] if counts["reference_units"] else None
        result[kind]=counts
    return dict(utterances=len(rows),empty_references=sum(not r["word"]["reference_units"] for r in rows),**result)


def evaluate(rows,literal=False):
    seen=set();details=[];groups=defaultdict(list)
    for row in rows:
        key,lang=row.get("id"),row.get("language")
        if (not isinstance(key,str) or not key.strip() or key in seen or
                not isinstance(lang,str) or not lang.strip()):
            raise ValueError("unique ID and language required")
        seen.add(key)
        a,b=(normalize(row.get(k),literal) for k in ("reference","hypothesis"))
        d=dict(id=key,language=lang,word=edits(a.split(),b.split()),
               character=edits(a.replace(" ",""),b.replace(" ","")))
        details.append(d);groups[lang].append(d)
    if not details:raise ValueError("empty captures")
    return dict(normalization="literal" if literal else "nfkc_casefold_punctuation_to_space",
                overall=summarize(details),by_language={k:summarize(v) for k,v in sorted(groups.items())},details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("pairs");p.add_argument("--literal",action="store_true")
    a=p.parse_args()
    try:r=evaluate(read(a.pairs),a.literal)
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
