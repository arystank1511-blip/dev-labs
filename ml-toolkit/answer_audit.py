"""Audit explicit claim decisions and citations against reviewed evidence labels.

Gold JSONL id,facts,retrieved (support_coverage format). Predictions JSONL
id,decisions {claim:{action:"affirm"|"deny"|"abstain",citations:[IDs]}}.
Affirm/deny require matching retrieved evidence; conflicts require abstaining.
This evaluates structured decisions, not free-form answer semantics.
"""
import argparse
import json
from support_coverage import evaluate


def audit(gold,predictions):
    gold=list(gold)
    truth=evaluate(gold)
    source={r["id"]:set(r["retrieved"]) for r in gold}
    predicted={}
    for r in predictions:
        key,dec=r.get("id"),r.get("decisions")
        if not isinstance(key,str) or not key.strip() or key in predicted or not isinstance(dec,dict):
            raise ValueError("unique prediction IDs and decision maps required")
        predicted[key]=dec
    if source.keys()!=predicted.keys():raise ValueError("prediction and gold query IDs differ")
    details=[]
    for r in truth["details"]:
        key=r["id"];p=predicted[key];claims=r["claims"]
        if p.keys()!=claims.keys():raise ValueError("exact claim decision coverage required")
        checks={}
        for name,ref in claims.items():
            decision=p[name]
            if not isinstance(decision,dict):raise ValueError("decision object required")
            action,citations=decision.get("action"),decision.get("citations")
            if action not in ("affirm","deny","abstain") or not isinstance(citations,list) or any(
                not isinstance(x,str) or not x.strip() for x in citations) or len(citations)!=len(set(citations)):
                raise ValueError("explicit action and distinct citations required")
            expected={"supported":"affirm","contradicted":"deny","conflict":"abstain","unknown":"abstain"}[ref["status"]]
            reason=None
            if set(citations)-source[key]:reason="citation_not_retrieved"
            elif action!=expected:reason="missed_known" if action=="abstain" else "unsupported_or_wrong_assertion"
            elif action=="abstain" and citations:reason="abstention_has_assertive_citations"
            elif action!="abstain":
                allowed=set(ref["support"] if action=="affirm" else ref["contradiction"])
                if not citations or set(citations)-allowed:reason="citation_not_supporting_decision"
            checks[name]=dict(expected=expected,action=action,valid=reason is None,reason=reason)
        details.append(dict(id=key,checks=checks,all_decisions_valid=all(c["valid"] for c in checks.values())))
    flat=[c for r in details for c in r["checks"].values()]
    return dict(queries=len(details),claims=len(flat),valid_claims=sum(c["valid"] for c in flat),
                fully_valid_queries=sum(r["all_decisions_valid"] for r in details),details=details)


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("gold");p.add_argument("predictions")
    a=p.parse_args()
    try:r=audit(read(a.gold),read(a.predictions))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return int(r["valid_claims"]!=r["claims"])


if __name__=="__main__":raise SystemExit(main())
