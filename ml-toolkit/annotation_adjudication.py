"""Resolve overlapping ordinal annotation assignments without silent consensus.

Plan JSONL item_id,reviewers (at least two independent IDs); reviews JSONL
item_id,reviewer,grade (0..5); adjudications JSONL item_id,reviewer,grade.
An adjudicator must not have reviewed that item and can resolve only complete
disagreement. Missing reviews remain incomplete; agreement needs no override.
Use pseudonymous IDs; no raw case text is required or exported.
"""
import argparse
import json
from bm25_search import read


def identifier(value):
    if not isinstance(value,str) or not value.strip():raise ValueError("nonempty ID required")
    return value


def grade(value):
    if type(value) is not int or not 0<=value<=5:raise ValueError("grade must be integer 0..5")
    return value


def resolve(plan,reviews,adjudications):
    assignments={}
    for row in plan:
        key=identifier(row.get("item_id"));reviewers=row.get("reviewers")
        if key in assignments or not isinstance(reviewers,list) or len(reviewers)<2:
            raise ValueError("unique items with at least two reviewers required")
        assigned=set(map(identifier,reviewers))
        if len(assigned)!=len(reviewers):raise ValueError("duplicate assigned reviewer")
        assignments[key]=assigned
    if not assignments:raise ValueError("empty annotation plan")
    values={key:{} for key in assignments}
    for row in reviews:
        key,reviewer=identifier(row.get("item_id")),identifier(row.get("reviewer"))
        if key not in assignments or reviewer not in assignments[key] or reviewer in values[key]:
            raise ValueError("review not uniquely assigned")
        values[key][reviewer]=grade(row.get("grade"))
    decisions={}
    for row in adjudications:
        key,reviewer=identifier(row.get("item_id")),identifier(row.get("reviewer"))
        if (key not in assignments or key in decisions or reviewer in assignments[key]
                or set(values[key])!=assignments[key] or len(set(values[key].values()))<2):
            raise ValueError("adjudication requires complete conflicting reviews and independent reviewer")
        decisions[key]=grade(row.get("grade"))
    details=[]
    for key in sorted(assignments):
        missing=sorted(assignments[key]-values[key].keys())
        if missing:status,final="incomplete",None
        elif key in decisions:status,final="adjudicated",decisions[key]
        elif len(set(values[key].values()))==1:status,final="agreement",next(iter(values[key].values()))
        else:status,final="conflict",None
        details.append(dict(item_id=key,status=status,grade=final,missing=missing,
                            grades=sorted(values[key].values())))
    return dict(complete=all(r["grade"] is not None for r in details),items=len(details),
                counts={s:sum(r["status"]==s for r in details)
                        for s in ("agreement","adjudicated","conflict","incomplete")},details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("plan","reviews","adjudications"):p.add_argument(name)
    a=p.parse_args()
    try:r=resolve(*map(read,(a.plan,a.reviews,a.adjudications)))
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["complete"])


if __name__=="__main__":raise SystemExit(main())
