"""Audit recorded RAG candidate exposure against explicit tenant policies.

Documents JSONL id,tenant,public,groups; queries JSONL id,tenant,groups;
captures JSONL id,stage,ranked. Public means public *inside its tenant*.
Otherwise a document needs an overlapping group. Blank groups grant no
access; unknown document IDs fail closed. Require every query to have each
declared stage. This is an offline metadata audit, not runtime enforcement;
report contains IDs and must stay within the appropriate audience.
"""
import argparse
import json
from bm25_search import read


def nonempty(value):
    return isinstance(value,str) and bool(value.strip())


def unique_ids(value):
    if not isinstance(value,list) or not all(nonempty(x) for x in value) or len(value)!=len(set(value)):
        raise ValueError("unique string ID list required")
    return set(value)


def index(rows,documents):
    result={}
    for r in rows:
        key,tenant=r.get("id"),r.get("tenant")
        if not nonempty(key) or key in result or not nonempty(tenant):
            raise ValueError("unique IDs and nonempty tenant required")
        groups=unique_ids(r.get("groups"))
        public=r.get("public",False)
        if documents and type(public) is not bool:
            raise ValueError("document public must be boolean")
        if documents and "public" not in r:
            raise ValueError("document public required")
        result[key]=(tenant,groups,public)
    if not result:
        raise ValueError("empty metadata")
    return result


def audit(documents,queries,captures,stages):
    docs,requests=index(documents,True),index(queries,False)
    stages=unique_ids(stages)
    if not stages:
        raise ValueError("at least one stage required")
    expected={(key,stage) for key in requests for stage in stages}
    seen=set()
    violations=[]
    totals={s:dict(candidates=0,denied=0,affected_queries=0) for s in sorted(stages)}
    for r in captures:
        key,stage=r.get("id"),r.get("stage")
        if not nonempty(key) or not nonempty(stage) or (key,stage) not in expected or (key,stage) in seen:
            raise ValueError("unknown or duplicate query/stage")
        seen.add((key,stage))
        ranked=r.get("ranked")
        unique_ids(ranked)
        tenant,groups,_=requests[key]
        totals[stage]["candidates"]+=len(ranked)
        affected=False
        for rank,doc in enumerate(ranked,1):
            if doc not in docs:
                reason="unknown_document"
            else:
                dtenant,dgroups,public=docs[doc]
                if tenant!=dtenant:reason="tenant_mismatch"
                elif not public and not groups.intersection(dgroups):reason="group_denied"
                else:continue
            totals[stage]["denied"]+=1
            affected=True
            violations.append(dict(id=key,stage=stage,doc_id=doc,rank=rank,reason=reason))
        totals[stage]["affected_queries"]+=int(affected)
    missing=[dict(id=key,stage=stage) for key,stage in sorted(expected-seen)]
    return dict(healthy=not (missing or violations),queries=len(requests),
                stages=totals,missing_captures=missing,violations=violations)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("documents","queries","captures"):p.add_argument(name)
    p.add_argument("--stages",nargs="+",required=True)
    a=p.parse_args()
    try:r=audit(read(a.documents),read(a.queries),read(a.captures),a.stages)
    except (OSError,ValueError,TypeError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))
    return int(not r["healthy"])


if __name__=="__main__":raise SystemExit(main())
