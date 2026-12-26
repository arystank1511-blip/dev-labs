"""Evaluate explicit supporting and contradicting evidence for required claims.

JSONL id, facts (claim ID -> {"supports":[IDs],"contradicts":[IDs]}), retrieved.
Empty support and contradiction lists are valid for unsupported claims.
Status: supported, contradicted, conflict, or unknown. Labels describe
what evidence establishes and must be authored/reviewed separately;
this utility does not infer entailment from citation text.
"""
import argparse
import json


def ids(v):
    if not isinstance(v,list) or any(not isinstance(x,str) or not x.strip() for x in v) or len(v)!=len(set(v)):
        raise ValueError("distinct nonempty evidence IDs required")
    return set(v)


def evaluate(rows):
    result=[];seen=set()
    for row in rows:
        key,facts=row.get("id"),row.get("facts")
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(facts,dict) or not facts:
            raise ValueError("unique case ID and nonempty claim map required")
        seen.add(key);retrieved=ids(row.get("retrieved"))
        claims={}
        for name,refs in facts.items():
            if not isinstance(name,str) or not name.strip() or not isinstance(refs,dict):
                raise ValueError("claim IDs and explicit evidence maps required")
            a,b=ids(refs.get("supports")),ids(refs.get("contradicts"))
            if a&b:raise ValueError("each evidence ID must have one relation per claim")
            support=sorted(a&retrieved);contra=sorted(b&retrieved)
            status=("conflict" if support and contra else "supported" if support else
                    "contradicted" if contra else "unknown")
            claims[name]=dict(status=status,support=support,contradiction=contra)
        counts={s:sum(r["status"]==s for r in claims.values())
                for s in ("supported","contradicted","conflict","unknown")}
        result.append(dict(id=key,claims=claims,counts=counts,all_supported=counts["supported"]==len(claims),
                           coverage=counts["supported"]/len(claims)))
    if not result:raise ValueError("empty cases")
    return dict(queries=len(result),all_supported=sum(r["all_supported"] for r in result),
                macro_coverage=sum(r["coverage"] for r in result)/len(result),
                claim_counts={s:sum(r["counts"][s] for r in result) for s in result[0]["counts"]},details=result)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("jsonl");a=p.parse_args()
    try:
        with open(a.jsonl,encoding="utf-8") as f:r=evaluate(json.loads(l) for l in f if l.strip())
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
