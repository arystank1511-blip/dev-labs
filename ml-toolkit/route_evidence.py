"""Check explicit directional route evidence against structured route requests.

Evidence JSONL: id, routes [{origin,destination,operates:bool}].
Requests JSONL: id,origin,destination,ranked (retrieved evidence IDs).
Origins/destinations are canonical IDs, not parsed natural language. A
reverse route is never inferred; contradictory explicit records fail closed.
"""
import argparse
import json


def route(row):
    origin,dest=row.get("origin"),row.get("destination")
    if not isinstance(origin,str) or not origin.strip() or not isinstance(dest,str) or not dest.strip() or origin==dest:
        raise ValueError("distinct canonical origin and destination required")
    return origin,dest


def check(evidence,queries):
    docs={}
    for row in evidence:
        key,entries=row.get("id"),row.get("routes")
        if not isinstance(key,str) or not key.strip() or key in docs or not isinstance(entries,list):
            raise ValueError("unique evidence IDs and route list required")
        seen={}
        for r in entries:
            pair=route(r);operates=r.get("operates")
            if type(operates) is not bool or pair in seen:
                raise ValueError("unique direction with explicit boolean required per evidence")
            seen[pair]=operates
        docs[key]=seen
    if not docs:raise ValueError("empty source registry")
    results=[];seen=set()
    for row in queries:
        key,rank=row.get("id"),row.get("ranked")
        if not isinstance(key,str) or not key.strip() or key in seen:raise ValueError("unique query IDs required")
        if not isinstance(rank,list) or any(not isinstance(d,str) or d not in docs for d in rank) or len(rank)!=len(set(rank)):
            raise ValueError("unique known evidence IDs required")
        pair=route(row);seen.add(key)
        yes=[d for d in rank if docs[d].get(pair) is True]
        no=[d for d in rank if docs[d].get(pair) is False]
        result="conflict" if yes and no else "operates" if yes else "not_operating" if no else "unknown"
        results.append(dict(id=key,decision=result,support=yes,contradiction=no))
    if not results:raise ValueError("empty requests")
    return results


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("evidence");p.add_argument("queries");a=p.parse_args()
    try:r=check(read(a.evidence),read(a.queries))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
