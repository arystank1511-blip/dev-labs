"""Build rolling text windows from nonoverlapping timestamped segments.

JSONL id,media_id,start_ms,end_ms,text. Each media is independently sorted;
overlap is rejected. Split runs at gaps greater than --max-gap-ms; windows
use segment count and stride, always covering tail segments. Empty text
segments are retained in provenance but wholly empty windows omitted.
No timing interpolation, ASR, or cross-media windows.
"""
import argparse
from collections import defaultdict
import json
import math
from bm25_search import read


def valid_number(x):
    return type(x) in (int,float) and math.isfinite(x)


def build(rows,size=2,stride=1,max_gap_ms=1000):
    if (type(size) is not int or type(stride) is not int or not 1<=stride<=size or
            not valid_number(max_gap_ms) or max_gap_ms<0):
        raise ValueError("require 1 <= stride <= size and nonnegative max gap")
    groups=defaultdict(list);ids=set()
    for row in rows:
        key,media,a,b,text=(row.get(k) for k in ("id","media_id","start_ms","end_ms","text"))
        if (not isinstance(key,str) or not key.strip() or key in ids or
                not isinstance(media,str) or not media.strip() or not isinstance(text,str) or
                not valid_number(a) or not valid_number(b) or not 0<=a<b):
            raise ValueError("unique segment IDs, media, text and finite positive intervals required")
        ids.add(key);groups[media].append(row)
    if not ids:raise ValueError("empty segments")
    out=[]
    for media,items in sorted(groups.items()):
        items.sort(key=lambda r:(r["start_ms"],r["end_ms"],r["id"]))
        runs=[[]]
        for item in items:
            if runs[-1]:
                gap=item["start_ms"]-runs[-1][-1]["end_ms"]
                if gap<0:raise ValueError("overlapping segments")
                if gap>max_gap_ms:runs.append([])
            runs[-1].append(item)
        for run in runs:
            for start in range(0,len(run),stride):
                batch=run[start:start+size];segment_ids=[r["id"] for r in batch]
                text=" ".join(r["text"].strip() for r in batch if r["text"].strip())
                if text:
                    out.append(dict(id=json.dumps([media,segment_ids],ensure_ascii=False,separators=(",",":")),
                                    media_id=media,segment_ids=segment_ids,start_ms=batch[0]["start_ms"],
                                    end_ms=batch[-1]["end_ms"],text=text))
                if start+size>=len(run):break
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("segments")
    p.add_argument("--size",type=int,default=2);p.add_argument("--stride",type=int,default=1)
    p.add_argument("--max-gap-ms",type=float,default=1000);a=p.parse_args()
    try:r=build(read(a.segments),a.size,a.stride,a.max_gap_ms)
    except (OSError,ValueError,AttributeError,OverflowError) as exc:p.exit(2,f"{exc}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
