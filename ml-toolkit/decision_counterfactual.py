"""Audit explicit expected decision transitions on controlled case pairs.

Plan JSONL id,base,variant,expected_base,expected_variant,perturbation.
Predictions JSONL id,decision. All referenced cases need predictions; missing
is separately reported, unexpected captures invalidate the evaluation.
Measure changes and correctness jointly: a wrong invariant answer is not a
pass. Perturbations and expected decisions are supplied by the benchmark;
this does not infer semantics or prove causal attribution.
"""
import argparse
from collections import defaultdict
import json
from bm25_search import read


def ident(v):
    if not isinstance(v,str) or not v.strip():raise ValueError("nonempty string ID required")
    return v


def evaluate(plan,predictions):
    pairs={};expected={}
    for row in plan:
        key,base,var,eb,ev,kind=(ident(row.get(n)) for n in
                               ("id","base","variant","expected_base","expected_variant","perturbation"))
        if key in pairs or base==var:raise ValueError("unique pair ID and distinct cases required")
        for case,decision in ((base,eb),(var,ev)):
            if case in expected and expected[case]!=decision:raise ValueError("inconsistent expected decision")
            expected[case]=decision
        pairs[key]=(base,var,eb,ev,kind)
    if not pairs:raise ValueError("empty perturbation plan")
    actual={}
    for row in predictions:
        key,decision=ident(row.get("id")),ident(row.get("decision"))
        if key in actual:raise ValueError("duplicate prediction")
        actual[key]=decision
    details=[]
    counts=defaultdict(lambda:dict(pairs=0,complete=0,both_correct=0,relation_correct=0))
    for key,(base,var,eb,ev,kind) in sorted(pairs.items()):
        a,b=actual.get(base),actual.get(var)
        complete=a is not None and b is not None
        relation=complete and (a==b)==(eb==ev)
        correct=complete and a==eb and b==ev
        count=counts[kind]
        count["pairs"]+=1;count["complete"]+=complete
        count["both_correct"]+=correct;count["relation_correct"]+=relation
        details.append(dict(id=key,perturbation=kind,complete=complete,
                            expected_change=eb!=ev,observed_change=a!=b if complete else None,
                            relation_correct=relation,both_correct=correct))
    missing=sorted(expected.keys()-actual.keys());extra=sorted(actual.keys()-expected.keys())
    return dict(passed=not missing and not extra and all(d["both_correct"] for d in details),
                pairs=len(details),both_correct=sum(d["both_correct"] for d in details),
                missing=missing,unexpected=extra,by_perturbation=dict(counts),details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("predictions")
    a=p.parse_args()
    try:r=evaluate(read(a.plan),read(a.predictions))
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["passed"])


if __name__=="__main__":raise SystemExit(main())
