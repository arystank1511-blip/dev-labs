"""Audit vector export identity against exact input text and encoder settings.

Inputs JSONL id,text; spec JSON model_sha256,tokenizer_sha256,prefix,pooling,
max_tokens,dimensions; export JSONL id,input_key,vector. The key binds the
UTF-8 text and exact spec via canonical JSON SHA-256. This detects stale
keys and malformed vectors, not whether vectors came from the encoder.
Use only trustworthy exports. No model loading, inference or uploads.
"""
import argparse
import hashlib
import json
import math
import re
from bm25_search import read


def spec_valid(spec):
    fields={"model_sha256","tokenizer_sha256","prefix","pooling","max_tokens","dimensions"}
    if not isinstance(spec,dict) or set(spec)!=fields:
        raise ValueError("invalid encoder spec fields")
    for k in ("model_sha256","tokenizer_sha256"):
        if not isinstance(spec[k],str) or not re.fullmatch(r"[0-9a-f]{64}",spec[k]):
            raise ValueError("expected lowercase SHA-256")
    for k in ("max_tokens","dimensions"):
        if type(spec[k]) is not int or spec[k]<1:
            raise ValueError("positive integer settings required")
    if not isinstance(spec["prefix"],str) or not isinstance(spec["pooling"],str) or not spec["pooling"].strip():
        raise ValueError("invalid prefix or pooling")


def input_key(text,spec):
    spec_valid(spec)
    if not isinstance(text,str):
        raise ValueError("string text required")
    raw=json.dumps({"spec":spec,"text":text},sort_keys=True,ensure_ascii=False,separators=(",",":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def index(rows):
    result={}
    for row in rows:
        key=row.get("id")
        if not isinstance(key,str) or not key.strip() or key in result:
            raise ValueError("unique nonempty IDs required")
        result[key]=row
    return result


def audit(inputs,export,spec):
    spec_valid(spec)
    source=index(inputs)
    vectors=index(export)
    if not source:
        raise ValueError("empty input set")
    expected={key:input_key(row.get("text"),spec) for key,row in source.items()}
    missing=sorted(source.keys()-vectors.keys())
    extra=sorted(vectors.keys()-source.keys())
    stale=[]
    malformed=[]
    for key,row in vectors.items():
        if key in source and row.get("input_key")!=expected[key]:
            stale.append(key)
        v=row.get("vector")
        if (not isinstance(v,list) or len(v)!=spec["dimensions"] or
                any(type(x) not in (int,float) or not math.isfinite(x) for x in v)):
            malformed.append(key)
    return dict(healthy=not (missing or extra or stale or malformed),inputs=len(source),
                vectors=len(vectors),missing=missing,extra=extra,stale=sorted(stale),
                malformed=sorted(malformed))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs");p.add_argument("spec");p.add_argument("export")
    a=p.parse_args()
    try:
        with open(a.spec,encoding="utf-8") as f:spec=json.load(f)
        result=audit(read(a.inputs),read(a.export),spec)
    except (OSError,ValueError,AttributeError,TypeError,OverflowError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(result,indent=2))
    return int(not result["healthy"])


if __name__=="__main__":
    raise SystemExit(main())
