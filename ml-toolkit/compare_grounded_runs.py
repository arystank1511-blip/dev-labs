"""Compare aligned retrieval runs on claim-level grounding controls.

Corpus, judgments and two or more ranked captures (id,ranked,scores).
The optional contrastive pair file is evaluated independently within
each arm. Report resolved claims (support or explicit contradiction) and
unknown/conflict separately from ranking hit and unsupported candidates.
No score calibration or answer generation is performed.
"""
import argparse
import json
from grounded_eval import evaluate,read
from rank_collision import report as collisions


def compare(corpus,judgments,runs,k,pairs=None):
    corpus,judgments=list(corpus),list(judgments)
    if not isinstance(runs,dict) or len(runs)<2 or any(not isinstance(n,str) or not n.strip() for n in runs):
        raise ValueError("at least two named runs required")
    pairs=list(pairs) if pairs is not None else None
    reports={};by_case={}
    for name,data in runs.items():
        data=list(data);r=evaluate(corpus,judgments,data,k)
        counts=r["grounding"]["claim_counts"]
        r["resolved_claims"]=counts["supported"]+counts["contradicted"]
        r["fully_resolved_cases"]=sum(not(d["grounding"]["counts"]["conflict"] or d["grounding"]["counts"]["unknown"])
                                       for d in r["details"])
        if pairs is not None:r["contrastive"]=collisions(data,pairs,k)
        for case in r.pop("details"):
            by_case.setdefault(case["id"],{})[name]=case
        reports[name]=r
    return dict(k=k,runs=reports,details=[dict(id=q,arms=results) for q,results in sorted(by_case.items())])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus");p.add_argument("judgments");p.add_argument("--run",nargs=2,action="append",metavar=("NAME","JSONL"),required=True)
    p.add_argument("--pairs");p.add_argument("--k",type=int,default=3)
    a=p.parse_args()
    try:
        if len({n for n,_ in a.run})!=len(a.run):raise ValueError("duplicate run name")
        r=compare(read(a.corpus),read(a.judgments),{n:read(f) for n,f in a.run},a.k,read(a.pairs) if a.pairs else None)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
