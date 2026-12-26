"""Convert completed candidate-pool judgments to graded relevance labels.

Queue JSONL item_id,query_id,document_id; human judgments item_id,grade
(integer 0..5). Requires every queued pair exactly once; does not assign
zero to candidates never reviewed. Output id,grades for graded_retrieval.
Queries with no queued pairs are not represented and need separate handling.
"""
import argparse
import json


def convert(queue,judgments):
    items={};pairs=set()
    for row in queue:
        item,q,d=(row.get(k) for k in ("item_id","query_id","document_id"))
        if any(not isinstance(x,str) or not x.strip() for x in (item,q,d)) or item in items or (q,d) in pairs:
            raise ValueError("unique item and query/document pair required")
        items[item]=(q,d);pairs.add((q,d))
    if not items:raise ValueError("empty review queue")
    grades={}
    for row in judgments:
        item,v=row.get("item_id"),row.get("grade")
        if not isinstance(item,str) or item not in items or item in grades or type(v) is not int or not 0<=v<=5:
            raise ValueError("unique known item with integer grade 0..5 required")
        grades[item]=v
    if grades.keys()!=items.keys():raise ValueError("review incomplete")
    output={}
    for item,(q,d) in items.items():output.setdefault(q,{})[d]=grades[item]
    return [dict(id=q,grades=dict(sorted(g.items()))) for q,g in sorted(output.items())]


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("queue");p.add_argument("judgments");a=p.parse_args()
    try:r=convert(read(a.queue),read(a.judgments))
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
