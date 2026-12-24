"""Turn reviewed duplicate pairs into connected groups for leakage-aware splits.

IDs JSONL: id. Pair JSONL: left,right. Emits id/group JSON rows; transitive
closure conservatively keeps related records in the same group, not proof
all members are duplicates. Group ID is lexicographically smallest member.
"""
import argparse
import json


def group(ids,pairs):
    parents={}
    for r in ids:
        key=r.get("id")
        if not isinstance(key,str) or not key.strip() or key in parents:
            raise ValueError("unique nonempty IDs required")
        parents[key]=key
    if not parents: raise ValueError("empty ID list")
    def find(k):
        while parents[k]!=k:
            parents[k]=parents[parents[k]]
            k=parents[k]
        return k
    for r in pairs:
        a,b=(r.get(x) for x in ("left","right"))
        if not isinstance(a,str) or not isinstance(b,str) or a not in parents or b not in parents or a==b:
            raise ValueError("pair must identify two distinct known IDs")
        x,y=sorted((find(a),find(b)))
        parents[y]=x
    return [dict(id=k,group=find(k)) for k in sorted(parents)]


def read(path):
    with open(path,encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ids")
    p.add_argument("pairs")
    args=p.parse_args()
    try:
        rows=group(read(args.ids),read(args.pairs))
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")
    for row in rows: print(json.dumps(row))


if __name__=="__main__":
    main()
