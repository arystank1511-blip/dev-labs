"""Calibrate a score gate on validation data and evaluate a disjoint holdout.

JSONL id,answerable (human boolean),score (finite number or null for no
candidate). Select highest supported coverage subject to an explicit
validation unsupported-acceptance ceiling; ties choose the stricter gate.
Optional source-family IDs on every row prevent related questions from
crossing validation and holdout; --require-family requires explicit grouping.
Abstention on no candidate is unconditional. This is selection, not
probability calibration or answer correctness.
"""
import argparse
import json
import math


def validate(rows):
    out={};classes=set()
    for r in rows:
        key,label,score=r.get("id"),r.get("answerable"),r.get("score")
        if not isinstance(key,str) or not key.strip() or key in out or type(label) is not bool:
            raise ValueError("unique IDs and boolean gold required")
        if score is not None and (type(score) not in (int,float) or not math.isfinite(score)):
            raise ValueError("finite numeric score or null required")
        classes.add(label);out[key]=(label,score)
    if classes!={True,False}:raise ValueError("both gold classes required in each split")
    return out


def evaluate(data,threshold):
    supported=sum(label for label,_ in data.values());unsupported=len(data)-supported
    accepted_supported=accepted_unsupported=0
    for label,score in data.values():
        if threshold is not None and score is not None and score>=threshold:
            accepted_supported+=label;accepted_unsupported+=not label
    return dict(supported=supported,unsupported=unsupported,accepted_supported=accepted_supported,
                accepted_unsupported=accepted_unsupported,supported_rate=accepted_supported/supported,
                unsupported_rate=accepted_unsupported/unsupported)


def calibrate(validation,holdout,max_unsupported,require_family=False):
    validation,holdout=list(validation),list(holdout)
    a,b=validate(validation),validate(holdout)
    grouped=require_family or any("family" in row for row in validation+holdout)
    if grouped:
        def families(rows):
            out=set()
            for r in rows:
                family=r.get("family")
                if not isinstance(family,str) or not family.strip():
                    raise ValueError("nonempty family required on every row")
                out.add(family)
            return out
        if families(validation)&families(holdout):
            raise ValueError("source families overlap validation and holdout")
    if a.keys()&b.keys():raise ValueError("validation and holdout IDs overlap")
    if type(max_unsupported) not in (int,float) or not 0<=max_unsupported<=1:
        raise ValueError("max unsupported rate must be within 0..1")
    # None explicitly represents an always-abstain policy.
    thresholds=[None]+sorted({v for _,v in a.values() if v is not None},reverse=True)
    evaluated=[(t,evaluate(a,t)) for t in thresholds]
    feasible=[(t,r) for t,r in evaluated if r["unsupported_rate"]<=max_unsupported]
    threshold,selected=max(feasible,key=lambda row:row[1]["supported_rate"])
    return dict(family_guard=grouped,threshold=threshold,always_abstain=threshold is None,max_validation_unsupported=max_unsupported,
                validation=selected,holdout=evaluate(b,threshold),
                validation_candidates=[dict(threshold=t,**r) for t,r in evaluated])


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("validation");p.add_argument("holdout");p.add_argument("--max-unsupported",type=float,default=0)
    p.add_argument("--require-family",action="store_true")
    a=p.parse_args()
    try:r=calibrate(read(a.validation),read(a.holdout),a.max_unsupported,a.require_family)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
