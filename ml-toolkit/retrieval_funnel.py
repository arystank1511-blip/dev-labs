"""Localize gold-document loss across a nested retrieval pipeline.

JSONL: id,gold (one or more relevant document IDs),stages (mapping from
stage name to distinct ordered document IDs). Explicit --stages order
defines a subset-only pipeline; reordering is allowed, additions rejected.
Reports first disappearance of each case's last gold and individual golds.
This is candidate relevance, not claim support or generated-answer quality.
"""
import argparse
import json
from bm25_search import read


def strings(items,allow_empty=False):
    if (not isinstance(items,list) or not allow_empty and not items
            or any(not isinstance(v,str) or not v.strip() for v in items) or len(items)!=len(set(items))):
        raise ValueError("distinct nonempty string IDs required")
    return set(items)


def evaluate(rows,stages):
    strings(stages)
    seen=set();details=[]
    totals={stage:dict(hit_cases=0,gold_found=0,exhausted_here=0,gold_lost_here=0) for stage in stages}
    for row in rows:
        key=row.get("id")
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("unique query IDs required")
        seen.add(key)
        gold=strings(row.get("gold"))
        ranks=row.get("stages")
        if not isinstance(ranks,dict) or ranks.keys()!=set(stages):raise ValueError("stage names must align")
        previous=None;remaining=set(gold);exhausted=None;losses={}
        for stage in stages:
            candidates=strings(ranks[stage],True)
            if previous is not None and not candidates<=previous:
                raise ValueError("downstream stage introduced new candidates")
            found=gold&candidates
            lost=remaining-found
            totals[stage]["hit_cases"]+=bool(found)
            totals[stage]["gold_found"]+=len(found)
            totals[stage]["gold_lost_here"]+=len(lost)
            if remaining and not found:
                exhausted=stage;totals[stage]["exhausted_here"]+=1
            losses[stage]=sorted(lost)
            previous=candidates;remaining=found
        details.append(dict(id=key,first_exhausted_stage=exhausted,gold_lost=losses,
                            final_gold=sorted(remaining),gold_count=len(gold)))
    if not seen:raise ValueError("empty queries")
    return dict(queries=len(seen),gold_total=sum(r["gold_count"] for r in details),
                stages=totals,details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("queries")
    p.add_argument("--stages",nargs="+",required=True);a=p.parse_args()
    try:r=evaluate(read(a.queries),a.stages)
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
