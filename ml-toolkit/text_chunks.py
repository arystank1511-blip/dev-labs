"""Chunk documents into overlapping whitespace-token windows with source offsets.

Input JSONL id,text; output chunk id,doc_id,start,end,text. Offsets are Python
Unicode character indices into the exact source, not byte or model token
offsets. Overlap is measured in whitespace tokens, not tokenizer tokens.
"""
import argparse
import json
import re


def chunk(rows,size,overlap):
    if type(size) is not int or type(overlap) is not int or size<1 or not 0<=overlap<size:
        raise ValueError("require 0 <= overlap < size")
    seen=set()
    for r in rows:
        key,text=r.get("id"),r.get("text")
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(text,str):
            raise ValueError("unique IDs and string text required")
        seen.add(key)
        words=list(re.finditer(r"\S+",text))
        if not words: raise ValueError("document has no tokens")
        for start in range(0,len(words),size-overlap):
            end=min(start+size,len(words))
            left,right=words[start].start(),words[end-1].end()
            yield dict(id=json.dumps([key,start],ensure_ascii=False,separators=(",",":")),
                       doc_id=key,start=left,end=right,text=text[left:right])
            if end==len(words): break
    if not seen: raise ValueError("empty corpus")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("--size",type=int,default=100)
    p.add_argument("--overlap",type=int,default=20)
    args=p.parse_args()
    try:
        with open(args.jsonl,encoding="utf-8") as f:
            result=list(chunk((json.loads(l) for l in f if l.strip()),args.size,args.overlap))
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")
    for row in result: print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":
    main()
