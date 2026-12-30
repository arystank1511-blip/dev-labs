"""Check response-cache reuse against explicit request identity dimensions.

JSONL rows id,key,tenant,principal_scope,corpus_revision,model_revision,
prompt_hash,hit_from (null for no reuse). A hit must reference an earlier
non-hit origin with same key and every identity field. Same key assigned
to different identities is also flagged even without an observed hit.
No actual caching, authentication, policy evaluation or secret data.
Use opaque scope identifiers and prompt hashes, never raw sensitive text.
"""
import argparse
import json
import re
from bm25_search import read


FIELDS=("tenant","principal_scope","corpus_revision","model_revision","prompt_hash")


def ident(v):
    return isinstance(v,str) and bool(v.strip())


def audit(rows):
    requests={};keys={};details=[]
    hits=0
    for row in rows:
        key,cid,origin=row.get("key"),row.get("id"),row.get("hit_from")
        identity=tuple(row.get(name) for name in FIELDS)
        if (not ident(key) or not ident(cid) or cid in requests or not all(ident(x) for x in identity)
                or not re.fullmatch(r"[0-9a-f]{64}",identity[-1])
                or "hit_from" not in row or origin is not None and not ident(origin)):
            raise ValueError("unique IDs and complete identity fields required")
        problems=[]
        if key in keys and keys[key]!=identity:
            problems.append(dict(reason="cache_key_collision",
                                 changed=[f for f,x,y in zip(FIELDS,identity,keys[key]) if x!=y]))
        keys.setdefault(key,identity)
        if origin is not None:
            hits+=1
            prior=requests.get(origin)
            if prior is None:
                problems.append(dict(reason="missing_previous_origin"))
            else:
                pkey,pidentity,phit=prior
                if phit is not None:problems.append(dict(reason="origin_not_fill"))
                if pkey!=key:problems.append(dict(reason="key_mismatch"))
                if pidentity!=identity:
                    problems.append(dict(reason="unsafe_reuse",
                                         changed=[f for f,x,y in zip(FIELDS,identity,pidentity) if x!=y]))
        requests[cid]=(key,identity,origin)
        if problems:details.append(dict(id=cid,problems=problems))
    if not requests:raise ValueError("empty trace")
    return dict(healthy=not details,requests=len(requests),hits=hits,
                affected=len(details),details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rows");a=p.parse_args()
    try:r=audit(read(a.rows))
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["healthy"])


if __name__=="__main__":raise SystemExit(main())
