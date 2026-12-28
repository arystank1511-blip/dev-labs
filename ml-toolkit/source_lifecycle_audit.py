"""Check recorded rankings for sources not valid at a requested instant.

Sources JSONL: id, family, known_at, valid_from, valid_until (null=open).
Queries JSONL: id, as_of, ranked. All timestamps timezone-aware ISO 8601.
Validity uses [valid_from,valid_until) and requires known_at <= as_of.
Multiple visible versions in the same family are ambiguous and flagged,
even when only one is ranked. This checks declared metadata, not actual
publication dates or whether a document answers a question.
"""
import argparse
from collections import defaultdict
import json
from bm25_search import read
from point_in_time_audit import timestamp


def identifier(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("nonempty ID required")
    return value


def audit(sources,queries):
    docs={}
    for row in sources:
        key,family=identifier(row.get("id")),identifier(row.get("family"))
        if key in docs or "valid_until" not in row:
            raise ValueError("unique source IDs and explicit valid_until required")
        known,start=timestamp(row.get("known_at")),timestamp(row.get("valid_from"))
        end=None if row["valid_until"] is None else timestamp(row["valid_until"])
        if end is not None and end<=start:
            raise ValueError("empty or reversed validity interval")
        docs[key]=(family,known,start,end)
    if not docs:
        raise ValueError("empty source catalog")
    seen=set()
    violations=[]
    ambiguous=[]
    for row in queries:
        key=identifier(row.get("id"))
        as_of=timestamp(row.get("as_of"))
        ranked=row.get("ranked")
        if key in seen or not isinstance(ranked,list):
            raise ValueError("unique query IDs and ranking list required")
        if len(set(map(identifier,ranked)))!=len(ranked):
            raise ValueError("duplicate ranked IDs")
        seen.add(key)
        visible=defaultdict(list)
        for doc,(family,known,start,end) in docs.items():
            if known<=as_of and start<=as_of and (end is None or as_of<end):
                visible[family].append(doc)
        # Only the families touched by this ranking are in scope.
        touched={docs[doc][0] for doc in ranked if doc in docs}
        for family in sorted(touched):
            if len(visible[family])>1:
                ambiguous.append(dict(id=key,family=family,visible_ids=sorted(visible[family])))
        for rank,doc in enumerate(ranked,1):
            if doc not in docs:reason="unknown_document"
            else:
                _,known,start,end=docs[doc]
                if known>as_of:reason="not_yet_known"
                elif start>as_of:reason="not_yet_effective"
                elif end is not None and as_of>=end:reason="expired"
                else:continue
            violations.append(dict(id=key,doc_id=doc,rank=rank,reason=reason))
    if not seen:
        raise ValueError("empty query capture")
    return dict(healthy=not(violations or ambiguous),queries=len(seen),
                violations=violations,ambiguous_families=ambiguous)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources");p.add_argument("queries");a=p.parse_args()
    try:r=audit(read(a.sources),read(a.queries))
    except (OSError,ValueError,TypeError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))
    return int(not r["healthy"])


if __name__=="__main__":raise SystemExit(main())
