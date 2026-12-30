"""Compare structured replay output against a reference JSON snapshot.

Object ordering is irrelevant; array ordering and missing/added keys matter.
Numbers compare exactly by default, optionally with absolute tolerance at
explicit numeric paths (JSON array of {path:[keys/indices],atol:number}).
Booleans never count as numbers. Every tolerance path must be observed.
No raw values are included in the diff; this is replay equality, not quality.
"""
import argparse
import json
import math
from jsonl_contract import unique_object,reject_constant


def number(v):
    return type(v) is int or type(v) is float and math.isfinite(v)


def compare(reference,replay,tolerances=()):
    limits={}
    for entry in tolerances:
        path,atol=entry.get("path"),entry.get("atol")
        if (not isinstance(path,list) or any(not (type(x) is str or type(x) is int and x>=0) for x in path)
                or tuple(path) in limits or not number(atol) or atol<0):
            raise ValueError("invalid or duplicate numeric tolerance path")
        limits[tuple(path)]=atol
    used=set();differences=[]
    def record(path,reason):differences.append(dict(path=list(path),reason=reason))
    def walk(a,b,path):
        if number(a) and number(b):
            if path in limits:used.add(path)
            if a!=b and abs(a-b)>limits.get(path,0):record(path,"numeric_change")
        elif type(a) is not type(b):
            record(path,"type_change")
        elif isinstance(a,dict):
            for key in sorted(a.keys()-b.keys()):record(path+(key,),"missing_key")
            for key in sorted(b.keys()-a.keys()):record(path+(key,),"added_key")
            for key in sorted(a.keys()&b.keys()):walk(a[key],b[key],path+(key,))
        elif isinstance(a,list):
            for i in range(min(len(a),len(b))):walk(a[i],b[i],path+(i,))
            for i in range(len(b),len(a)):record(path+(i,),"missing_item")
            for i in range(len(a),len(b)):record(path+(i,),"added_item")
        elif isinstance(a,float):
            # Includes nonfinite overflow in JSON numbers (e.g. 1e900).
            record(path,"invalid_numeric_value")
        elif a!=b:record(path,"value_change")
    walk(reference,replay,())
    for path in limits.keys()-used:record(path,"unused_tolerance")
    return dict(match=not differences,differences=differences,tolerances_used=len(used))


def read(path):
    with open(path,encoding="utf-8") as f:
        return json.load(f,object_pairs_hook=unique_object,parse_constant=reject_constant)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference");p.add_argument("replay");p.add_argument("--tolerances")
    a=p.parse_args()
    try:r=compare(read(a.reference),read(a.replay),read(a.tolerances) if a.tolerances else [])
    except (OSError,ValueError,AttributeError,TypeError,OverflowError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["match"])


if __name__=="__main__":raise SystemExit(main())
