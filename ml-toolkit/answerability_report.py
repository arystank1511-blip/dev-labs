"""Evaluate explicit answer/abstain decisions on supported and unsupported queries.

JSONL rows: id, answerable (gold boolean), answered (prediction boolean),
optional language. Reports counts and rates separately; does not judge the
correctness of answers to answerable queries, nor infer support from scores.
"""
import argparse
import json


def report(rows):
    seen=set()
    groups={}
    def add(group,row):
        counts=groups.setdefault(group,dict(supported=0,unsupported=0,
                                            answered_supported=0,answered_unsupported=0))
        key="supported" if row["answerable"] else "unsupported"
        counts[key]+=1
        counts["answered_"+key]+=row["answered"]
    for row in rows:
        key=row.get("id")
        language=row.get("language","unspecified")
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("unique nonempty IDs required")
        if type(row.get("answerable")) is not bool or type(row.get("answered")) is not bool:
            raise ValueError("explicit boolean labels and decisions required")
        if not isinstance(language,str) or not language.strip():
            raise ValueError("language must be a nonempty string")
        seen.add(key)
        add(None,row)
        add(language,row)
    if not seen:raise ValueError("no queries")
    for c in groups.values():
        c["supported_answer_rate"]=c["answered_supported"]/c["supported"] if c["supported"] else None
        c["unsupported_answer_rate"]=c["answered_unsupported"]/c["unsupported"] if c["unsupported"] else None
        c["unsupported_abstained"]=c["unsupported"]-c["answered_unsupported"]
    return dict(queries=len(seen),overall=groups.pop(None),by_language=groups)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    a=p.parse_args()
    try:
        with open(a.jsonl,encoding="utf-8") as f:
            result=report(json.loads(l) for l in f if l.strip())
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
