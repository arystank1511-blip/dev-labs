"""Match annotated and detected nonoverlapping time intervals one-to-one.

JSONL rows id,reference,predicted; each interval {id,start_ms,end_ms}.
Intervals in each list must be chronological, nonoverlapping, half-open.
Dynamic programming maximizes matched pairs at minimum IoU, then total IoU.
Reports misses, extras and onset/offset errors; not text/semantic alignment.
"""
import argparse
import json
import math
from bm25_search import read


def valid_number(x):
    return type(x) in (float,int) and math.isfinite(x)


def intervals(rows):
    if not isinstance(rows,list):raise ValueError("interval array required")
    seen=set();end=0
    for row in rows:
        key,a,b=row.get("id"),row.get("start_ms"),row.get("end_ms")
        if (not isinstance(key,str) or not key.strip() or key in seen or
                not valid_number(a) or not valid_number(b) or not end<=a<b):
            raise ValueError("unique IDs and sorted nonoverlapping positive intervals required")
        seen.add(key);end=b
    return rows


def iou(a,b):
    overlap=max(0,min(a["end_ms"],b["end_ms"])-max(a["start_ms"],b["start_ms"]))
    return overlap/(max(a["end_ms"],b["end_ms"])-min(a["start_ms"],b["start_ms"]))


def align(ref,pred,threshold):
    ref,pred=intervals(ref),intervals(pred)
    n,m=len(ref),len(pred)
    if (n+1)*(m+1)>250_000:raise ValueError("too many interval pairs")
    dp=[[(0,0.0,None) for _ in range(m+1)] for _ in range(n+1)]
    for i in range(1,n+1):dp[i][0]=(0,0.0,"ref")
    for j in range(1,m+1):dp[0][j]=(0,0.0,"pred")
    for i in range(1,n+1):
        for j in range(1,m+1):
            options=[(*dp[i-1][j][:2],"ref"),(*dp[i][j-1][:2],"pred")]
            score=iou(ref[i-1],pred[j-1])
            if score>=threshold:
                count,value,_=dp[i-1][j-1]
                options.insert(0,(count+1,value+score,"pair"))
            dp[i][j]=max(options,key=lambda x:x[:2])
    i,j=n,m;matches=[];miss=[];extra=[]
    while i or j:
        direction=dp[i][j][2]
        if direction=="pair":
            a,b=ref[i-1],pred[j-1]
            matches.append(dict(reference_id=a["id"],predicted_id=b["id"],iou=iou(a,b),
                                start_error_ms=b["start_ms"]-a["start_ms"],end_error_ms=b["end_ms"]-a["end_ms"]))
            i-=1;j-=1
        elif direction=="ref":miss.append(ref[i-1]["id"]);i-=1
        else:extra.append(pred[j-1]["id"]);j-=1
    return dict(matches=matches[::-1],missed=miss[::-1],extra=extra[::-1])


def evaluate(rows,threshold=.5):
    if not valid_number(threshold) or not 0<threshold<=1:raise ValueError("IoU threshold must be in (0,1]")
    details=[];seen=set()
    for row in rows:
        key=row.get("id")
        if not isinstance(key,str) or not key.strip() or key in seen:raise ValueError("unique record ID required")
        seen.add(key);details.append(dict(id=key,**align(row.get("reference"),row.get("predicted"),threshold)))
    if not details:raise ValueError("empty captures")
    m=sum(len(r["matches"]) for r in details);miss=sum(len(r["missed"]) for r in details)
    extra=sum(len(r["extra"]) for r in details)
    return dict(threshold=threshold,matched=m,missed=miss,extra=extra,
                precision=m/(m+extra) if m+extra else None,recall=m/(m+miss) if m+miss else None,details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rows");p.add_argument("--iou",type=float,default=.5)
    a=p.parse_args()
    try:r=evaluate(read(a.rows),a.iou)
    except (OSError,ValueError,AttributeError,OverflowError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
