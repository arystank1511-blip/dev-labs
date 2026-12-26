"""Generate an explicit oracle decision control from reviewed evidence labels.

Input id,facts,retrieved as support_coverage. Output id,decisions for
answer_audit. Known supported claims affirm; explicit contradictions deny;
unknown and conflicting claims abstain. This is an annotation-derived
reference, NOT a model prediction or evidence extraction algorithm.
"""
import argparse
import json
from support_coverage import evaluate


def produce(rows):
    checked=evaluate(rows)
    result=[]
    for case in checked["details"]:
        decisions={}
        for claim,f in case["claims"].items():
            status=f["status"]
            action="affirm" if status=="supported" else "deny" if status=="contradicted" else "abstain"
            ids=f["support"] if action=="affirm" else f["contradiction"] if action=="deny" else []
            decisions[claim]=dict(action=action,citations=ids[:1])
        result.append(dict(id=case["id"],decisions=decisions))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("reviewed");a=p.parse_args()
    try:
        with open(a.reviewed,encoding="utf-8") as f:r=produce(json.loads(l) for l in f if l.strip())
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
