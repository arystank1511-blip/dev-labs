"""Check caption timing and code-point reading load using explicit thresholds.

JSONL id,duration_ms,cues [{id,start_ms,end_ms,text}]. Cues must appear in
chronological order. Diagnose overlap, out-of-bounds, short duration, line
width/count and visible code points per second; line breaks are excluded
from reading load, spaces within lines included. No universal style standard
or actual human readability guarantee is claimed.
"""
import argparse
import json
import math
from bm25_search import read


def finite(v):
    return type(v) in (int,float) and math.isfinite(v)


def evaluate(rows,max_cps,max_chars,max_lines,min_duration_ms):
    if (not finite(max_cps) or max_cps<=0 or type(max_chars) is not int or max_chars<1
            or type(max_lines) is not int or max_lines<1 or
            not finite(min_duration_ms) or min_duration_ms<0):
        raise ValueError("invalid explicit caption limits")
    seen=set();details=[];total=0
    for row in rows:
        key,duration,cues=row.get("id"),row.get("duration_ms"),row.get("cues")
        if (not isinstance(key,str) or not key.strip() or key in seen or not finite(duration) or
                duration<=0 or not isinstance(cues,list)):
            raise ValueError("unique media ID, duration and cue list required")
        seen.add(key);ids=set();previous_start=None;last_end=None;checks=[]
        for cue in cues:
            name,a,b,text=(cue.get(k) for k in ("id","start_ms","end_ms","text"))
            if (not isinstance(name,str) or not name.strip() or name in ids or
                    not finite(a) or not finite(b) or not isinstance(text,str) or not text.strip() or b<=a):
                raise ValueError("unique cue ID, positive duration and nonblank text required")
            ids.add(name);total+=1
            lines=text.splitlines();count=sum(map(len,lines));seconds=(b-a)/1000
            cps=count/seconds;problems=[]
            if a<0 or b>duration:problems.append("out_of_bounds")
            if previous_start is not None and a<previous_start:problems.append("out_of_order")
            if last_end is not None and a<last_end:problems.append("overlap")
            if b-a<min_duration_ms:problems.append("too_short")
            if len(lines)>max_lines:problems.append("too_many_lines")
            if max(map(len,lines))>max_chars:problems.append("line_too_long")
            if cps>max_cps:problems.append("reading_load")
            checks.append(dict(cue_id=name,characters=count,chars_per_second=cps,problems=problems))
            previous_start=a;last_end=b if last_end is None else max(last_end,b)
        details.append(dict(id=key,cues=checks))
    if not details or not total:raise ValueError("at least one recording and cue required")
    flagged=sum(bool(c["problems"]) for r in details for c in r["cues"])
    return dict(passed=flagged==0,recordings=len(details),cues=total,flagged=flagged,details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rows")
    p.add_argument("--max-cps",type=float,required=True);p.add_argument("--max-chars",type=int,required=True)
    p.add_argument("--max-lines",type=int,required=True);p.add_argument("--min-duration-ms",type=float,required=True)
    a=p.parse_args()
    try:r=evaluate(read(a.rows),a.max_cps,a.max_chars,a.max_lines,a.min_duration_ms)
    except (OSError,ValueError,AttributeError,OverflowError,ZeroDivisionError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2,allow_nan=False));return int(not r["passed"])


if __name__=="__main__":raise SystemExit(main())
