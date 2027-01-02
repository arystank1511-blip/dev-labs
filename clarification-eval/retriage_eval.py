"""Evaluate repeated answered slots, remaining blockers, and stage contrasts."""
import argparse
from collections import defaultdict
import json

from local_probe import VOCAB
from prompt_check import read_rows
from retriage_contrast import prepare


def evaluate(gold,predictions):
    prepare(gold)
    if gold.keys()!=predictions.keys():
        raise ValueError("complete prediction IDs must match contrast fixture")
    groups=defaultdict(lambda:{"cases":0,"exact":0,"remaining_slots":0,"missed_remaining":0,
                               "answered_slots":0,"reasked_answered":0,"unrelated_requested":0})
    rows=[]
    pairs=defaultdict(dict)
    for key,contract in gold.items():
        slots=predictions[key].get("predicted")
        if not isinstance(slots,list) or any(s not in VOCAB for s in slots) or len(set(slots))!=len(slots):
            raise ValueError(f"{key}: invalid predicted slots")
        observed=set(slots)
        expected=set(contract["expected"])
        answered=set(contract["responses"])
        missed=expected-observed
        repeated=answered&observed
        unrelated=observed-expected-answered
        exact=observed==expected
        for name in ("overall",contract["language"],contract["stage"]):
            group=groups[name]
            group["cases"]+=1
            group["exact"]+=int(exact)
            group["remaining_slots"]+=len(expected)
            group["missed_remaining"]+=len(missed)
            group["answered_slots"]+=len(answered)
            group["reasked_answered"]+=len(repeated)
            group["unrelated_requested"]+=len(unrelated)
        rows.append({"id":key,"exact":exact,"missed_remaining":sorted(missed),
                     "reasked_answered":sorted(repeated),"unrelated_requested":sorted(unrelated)})
        pairs[contract["family"],contract["language"]][contract["stage"]]=exact
    both=[{"family":family,"language":lang} for (family,lang),states in pairs.items() if all(states.values())]
    return {"groups":dict(groups),"both_stage_exact":len(both),"stage_pairs":len(pairs),
            "both_stage_exact_ids":both,"rows":rows}


def compare(gold,left,right):
    a,b=(evaluate(gold,x) for x in (left,right))
    groups={name:{k:b["groups"][name][k]-v for k,v in group.items()} for name,group in a["groups"].items()}
    return {"left":a,"right":b,"right_minus_left":groups,
            "both_stage_exact_delta":b["both_stage_exact"]-a["both_stage_exact"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gold")
    p.add_argument("left")
    p.add_argument("--right")
    args=p.parse_args()
    try:
        gold,left=read_rows(args.gold),read_rows(args.left)
        result=compare(gold,left,read_rows(args.right)) if args.right else evaluate(gold,left)
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    raise SystemExit(main())
