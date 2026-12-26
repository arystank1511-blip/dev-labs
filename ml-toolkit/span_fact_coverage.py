"""Measure whether packed context covers required annotated source spans.

Gold JSONL id,facts {claim:[{doc_id,start,end},...]}, alternatives per claim.
Context JSONL id,fragments (doc_id,start,end). Half-open Unicode offsets.
Adjacent/overlapping fragments may jointly cover a span; a partial overlap
alone never qualifies. This measures availability, not semantic entailment.
"""
import argparse
import json


def span(r):
    if not isinstance(r,dict):raise ValueError("span object required")
    doc,start,end=(r.get(k) for k in ("doc_id","start","end"))
    if not isinstance(doc,str) or not doc.strip() or type(start) is not int or type(end) is not int or not 0<=start<end:
        raise ValueError("nonempty document ID and proper integer offsets required")
    return doc,start,end


def union(rows):
    d={}
    for r in rows:
        doc,a,b=span(r);d.setdefault(doc,[]).append((a,b))
    for doc,spans in d.items():
        merged=[]
        for a,b in sorted(spans):
            if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
            else:merged.append((a,b))
        d[doc]=merged
    return d


def evaluate(gold,contexts):
    c={}
    for r in contexts:
        key,fr=r.get("id"),r.get("fragments")
        if not isinstance(key,str) or not key.strip() or key in c or not isinstance(fr,list):
            raise ValueError("unique query ID and fragment list required")
        c[key]=union(fr)
    seen=set();details=[]
    for r in gold:
        key,facts=r.get("id"),r.get("facts")
        if not isinstance(key,str) or key in seen or key not in c or not isinstance(facts,dict) or not facts:
            raise ValueError("unique matching IDs and required facts required")
        seen.add(key);covered=[]
        for fact,alts in facts.items():
            if not isinstance(fact,str) or not fact.strip() or not isinstance(alts,list) or not alts:
                raise ValueError("nonempty fact ID and annotated spans required")
            spans=[span(s) for s in alts]
            if any(any(x<=a and b<=y for x,y in c[key].get(doc,[])) for doc,a,b in spans):
                covered.append(fact)
        details.append(dict(id=key,covered=sorted(covered),missing=sorted(set(facts)-set(covered)),
                            coverage=len(covered)/len(facts)))
    if not details or seen!=c.keys():raise ValueError("context and gold IDs must match exactly")
    return dict(queries=len(details),complete_cases=sum(not r["missing"] for r in details),
                macro_coverage=sum(r["coverage"] for r in details)/len(details),details=details)


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("gold");p.add_argument("contexts");a=p.parse_args()
    try:r=evaluate(read(a.gold),read(a.contexts))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
