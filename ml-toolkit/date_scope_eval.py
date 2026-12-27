"""Compare same-language cycle retrieval against scoped fact resolution.

The source and expected values are manually labeled. The optional narrow
parser supplies request metadata; it is scored separately from retrieval.
No model extraction or generalization beyond these cases is claimed.
"""
import argparse
import json
from bm25_search import read
from exam_scope_parser import parse
from scoped_facts import resolve


def evaluate(corpus,evidence,queries,rankings,k=3):
    if type(k) is not int or k<1:
        raise ValueError("positive k required")
    docs={d["id"]:d for d in corpus}
    ev={d["id"]:d for d in evidence}
    rank={r["id"]:r["ranked"] for r in rankings}
    if len(docs)!=len(corpus) or len(ev)!=len(evidence) or set(docs)!=set(ev):
        raise ValueError("corpus and source annotation IDs must be unique and aligned")
    if len(rank)!=len(rankings) or set(rank)!={q["id"] for q in queries} or len(rank)!=len(queries):
        raise ValueError("query and rank IDs must be unique and aligned")
    detail=[]
    for q in queries:
        full=rank[q["id"]]
        if not isinstance(full,list) or len(set(full))!=len(full) or any(d not in docs for d in full):
            raise ValueError("invalid ranked document IDs")
        top=full[:k]
        year=q["cycle"]; field=q["field"]
        expected=q["expected"]
        relevant={d for d in docs if ev[d]["family"]==q["family"] and ev[d]["cycle"]==year
                  and ev[d]["facts"].get(field)==expected and docs[d]["language"]==q["language"]} if year is not None else set()
        if year is not None and not relevant:
            raise ValueError("explicit cycle query must have a relevant annotated passage")
        parsed=parse(q["text"])
        parser_ok=parsed["cycle"]==year and parsed["field"]==field and parsed["status"]==("parsed" if year is not None else "clarify_cycle")
        request=dict(id=q["id"],family=q["family"],cycle=parsed["cycle"],field=parsed["field"] or field,ranked=top)
        resolved=resolve(evidence,[request])[0] if parsed["status"] in ("parsed","clarify_cycle") else dict(decision="unsupported_request",value=None,evidence={})
        correct=parser_ok and resolved["decision"]==("supported" if year is not None else "clarify_cycle") and resolved["value"]==expected
        naive=ev[top[0]]["facts"].get(field) if top else None
        # A bare query requires clarification; even a coincidentally correct value is not sufficient.
        detail.append(dict(id=q["id"],text=q["text"],language=q["language"],cycle=year,expected=expected,ranked=top,
                           top1_hit=(bool(top and top[0] in relevant) if year is not None else None),
                           topk_hit=(bool(relevant.intersection(top)) if year is not None else None),
                           naive_value=naive,naive_correct=year is not None and naive==expected and ev[top[0]]["cycle"]==year if top else False,
                           parser_correct=parser_ok,decision=resolved["decision"],value=resolved["value"],evidence=resolved["evidence"],correct=correct))
    if not detail:raise ValueError("empty queries")
    explicit=[r for r in detail if r["cycle"] is not None]
    unspecified=[r for r in detail if r["cycle"] is None]
    return dict(k=k,explicit_cases=len(explicit),ambiguous_cases=len(unspecified),
                hit1=sum(r["top1_hit"] for r in explicit),hitk=sum(r["topk_hit"] for r in explicit),
                naive_correct=sum(r["naive_correct"] for r in explicit),resolved_correct=sum(r["correct"] for r in explicit),
                clarified=sum(r["correct"] for r in unspecified),parser_correct=sum(r["parser_correct"] for r in detail),details=detail)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("corpus","evidence","queries","rankings"):p.add_argument(field)
    p.add_argument("--k",type=int,default=3);a=p.parse_args()
    try:r=evaluate(*map(read,(a.corpus,a.evidence,a.queries,a.rankings)),k=a.k)
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
