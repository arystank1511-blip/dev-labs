"""Compare two retrieval runs for claim-grounding regressions.

Reuses identical source and reviewed judgments. A previously resolved claim
(supported or contradicted) regresses if its status changes. Newly conflicting
claims are flagged even if previously unknown; positive support and explicit
denial are not interchangeable. --fail-on-regression enables a CI gate.
"""
import argparse
import json
from grounded_eval import evaluate,read


def compare(corpus,judgments,reference,candidate,k):
    corpus,judgments=list(corpus),list(judgments)
    a,b=evaluate(corpus,judgments,reference,k),evaluate(corpus,judgments,candidate,k)
    def statuses(r):
        return {case["id"]:{f:x["status"] for f,x in case["grounding"]["claims"].items()}
                for case in r["details"]}
    before,after=statuses(a),statuses(b)
    resolved={"supported","contradicted"}
    regressed=[];improved=[];changed=[]
    for key,claims in before.items():
        for fact,old in claims.items():
            new=after[key][fact]
            if old==new:continue
            row=dict(id=key,claim=fact,before=old,after=new)
            changed.append(row)
            if old in resolved or new=="conflict":regressed.append(row)
            elif new in resolved:improved.append(row)
    return dict(k=k,queries=len(before),changed=changed,regressed=regressed,improved=improved,
                reference_hits=a["hitk"],candidate_hits=b["hitk"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for f in ("corpus","judgments","reference","candidate"):p.add_argument(f)
    p.add_argument("--k",type=int,default=3);p.add_argument("--fail-on-regression",action="store_true");a=p.parse_args()
    try:r=compare(read(a.corpus),read(a.judgments),read(a.reference),read(a.candidate),a.k)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return int(a.fail_on_regression and bool(r["regressed"]))


if __name__=="__main__":raise SystemExit(main())
