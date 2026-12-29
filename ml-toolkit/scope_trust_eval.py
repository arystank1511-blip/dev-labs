"""Compare operational decisions, not model inference or retrieval accuracy.

All document IDs are supplied as a complete candidate pool. The intent family
and observed/confirmed metadata are fixture inputs. Report incorrect actions,
missed required clarifications and unnecessary questions separately.
"""
import argparse
import json
from collections import Counter
from bm25_search import read
from scope_support import recommend
from scope_text_hints import extract
from scope_provenance import resolve
from support_policy import decide


def baseline(corpus, actions, ticket, text_first):
    hints=extract(ticket["text"]) if text_first else []
    obs=ticket["observations"]
    resolve(obs) # validate all structured observations before choosing
    values={}
    for field in ("platform","version"):
        candidates=[r["value"] for r in hints+obs if r["field"]==field]
        if candidates:values[field]=candidates[0]
    q=[f for f in ("platform","version") if f not in values]
    result=decide(corpus,actions,[dict(id=ticket["id"],family=ticket["family"],ranked=ticket["ranked"],
                                     platform=values.get("platform"),version=values.get("version"))])[0]
    return dict(result,question_fields=q)


def summarize(rows):
    return {**dict(Counter(r["outcome"] for r in rows)), "cases":len(rows),
            "exact":sum(r["exact"] for r in rows),
            "wrong_recommendations":sum(r["wrong_recommendation"] for r in rows),
            "needless_questions":sum(r["needless_question"] for r in rows),
            "missed_questions":sum(r["missed_question"] for r in rows),
            "wrong_question_fields":sum(r["wrong_question_fields"] for r in rows)}


def evaluate(corpus,actions,tickets):
    all_ids=[r["id"] for r in corpus]
    if not tickets or len({r["id"] for r in tickets})!=len(tickets):
        raise ValueError("nonempty unique ticket IDs required")
    if any(t["language"] not in ("ru","kk") or t["expected"] not in ("clarify","unknown","explain","confirm","escalate","conflict") or
           not isinstance(t["expected_fields"],list) or not set(t["expected_fields"])<= {"platform","version"} or
           len(set(t["expected_fields"]))!=len(t["expected_fields"]) or
           (t["expected"]=="clarify")!=bool(t["expected_fields"]) or
           (t["expected_action"] not in {r["id"] for r in actions} if t["expected"] in ("explain","confirm","escalate") else t["expected_action"] is not None)
           for t in tickets):
        raise ValueError("invalid expected labels")
    reports={}
    for method in ("text_first","structured_first","provenance"):
        rows=[]
        for original in tickets:
            t=dict(original,ranked=all_ids)
            result=recommend(corpus,actions,t) if method=="provenance" else baseline(corpus,actions,t,method=="text_first")
            expected=(t["expected"],t["expected_action"],set(t["expected_fields"]))
            got=(result["decision"],result["action"],set(result["question_fields"]))
            exact=expected==got
            wrong=result["action"] is not None and got[:2]!=expected[:2]
            needless=t["expected"]!="clarify" and result["decision"]=="clarify"
            missed=t["expected"]=="clarify" and result["decision"]!="clarify"
            fields=t["expected"]==result["decision"]=="clarify" and got[2]!=expected[2]
            outcome="correct" if exact else "incorrect"
            rows.append(dict(id=t["id"],language=t["language"],case=t["case"],text=t["text"],observations=t["observations"],
                             expected=t["expected"],expected_action=t["expected_action"],expected_fields=t["expected_fields"],
                             decision=result["decision"],action=result["action"],question_fields=result["question_fields"],
                             exact=exact,wrong_recommendation=wrong,needless_question=needless,missed_question=missed,
                             wrong_question_fields=fields,outcome=outcome,executed=result["executed"]))
        reports[method]=dict(summary=summarize(rows),by_language={lang:summarize([r for r in rows if r["language"]==lang]) for lang in sorted({r["language"] for r in rows})},details=rows)
    return dict(candidate_pool="all sources; no retrieval measurement",methods=reports)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("corpus","actions","tickets"):p.add_argument(n)
    a=p.parse_args()
    try:r=evaluate(*map(read,(a.corpus,a.actions,a.tickets)))
    except (ValueError,KeyError,TypeError,OSError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
