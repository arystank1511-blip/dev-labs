"""Compare lexical retrieval over reference and manually perturbed transcripts.

Segments JSONL: id,media_id,start_ms,end_ms,reference,hypothesis.
Queries JSONL: id,language,text,relevant(segment IDs),facts(array of {id,
sources:segment IDs,accepted:phrases,forbidden:phrases}). Fact labels apply
only within annotated sources. A top window recovers its segment IDs once.
Report location hit, globally retained and retrieved literal facts separately;
manual annotations define evidence, not semantic extraction or ASR quality.
"""
import argparse
from collections import defaultdict
import json
from bm25_search import read,search
from timed_transcript_windows import build
from transcript_phrase_audit import norm,variants,contains


def ids(items):
    if (not isinstance(items,list) or not items or any(not isinstance(x,str) or not x.strip() for x in items)
            or len(items)!=len(set(items))):raise ValueError("distinct nonempty ID list required")
    return set(items)


def label_queries(queries,segments):
    seen=set();out=[]
    for q in queries:
        key=q.get("id");lang=q.get("language");text=q.get("text")
        if (not isinstance(key,str) or not key.strip() or key in seen or not isinstance(lang,str)
                or not lang.strip() or not isinstance(text,str) or not text.strip()):
            raise ValueError("unique query ID, language and text required")
        seen.add(key);relevant=ids(q.get("relevant"))
        if not relevant<=segments.keys():raise ValueError("unknown relevant segment")
        facts=q.get("facts");names=set();labels=[]
        if not isinstance(facts,list) or not facts:raise ValueError("nonempty facts required")
        for fact in facts:
            name=fact.get("id");sources=ids(fact.get("sources"))
            if not isinstance(name,str) or not name.strip() or name in names or not sources<=relevant:
                raise ValueError("unique fact IDs and sources within relevant segments required")
            names.add(name);good=variants(fact.get("accepted"),True);bad=variants(fact.get("forbidden"),False)
            if good&bad:raise ValueError("contradictory label")
            labels.append((name,sources,good,bad))
        out.append(dict(id=key,language=lang,text=text,relevant=relevant,facts=labels))
    if not out:raise ValueError("empty queries")
    return out


def status(fact,sources,texts):
    _,annotated,good,bad=fact
    selected=[texts[s] for s in annotated&sources]
    a=any(contains(t,phrase) for t in selected for phrase in good)
    b=any(contains(t,phrase) for t in selected for phrase in bad)
    return "conflicting" if b else "retained" if a else "missing"


def summarize(rows):
    return dict(queries=len(rows),location_hits=sum(r["location_hit"] for r in rows),
                complete_facts=sum(r["complete_facts"] for r in rows),
                global_retained=sum(f["global"]=="retained" for r in rows for f in r["facts"]),
                retrieved_retained=sum(f["retrieved"]=="retained" for r in rows for f in r["facts"]),
                required_facts=sum(len(r["facts"]) for r in rows))


def evaluate(segments,queries,mode="word",k=2,size=1,stride=1,max_gap_ms=1000):
    segments=list(segments);indexed={}
    if mode not in ("word","char3") or type(k) is not int or k<1:raise ValueError("invalid ranking parameters")
    for r in segments:
        key=r.get("id")
        if not isinstance(key,str) or not key.strip() or key in indexed:raise ValueError("unique segment ID required")
        indexed[key]=r
    labels=label_queries(queries,indexed);result={}
    for capture in ("reference","hypothesis"):
        texts={s:norm(r.get(capture)) for s,r in indexed.items()}
        windows=build([dict(r,text=r[capture]) for r in segments],size,stride,max_gap_ms)
        window_map={w["id"]:w for w in windows}
        query_rows=[dict(id=q["id"],text=q["text"]) for q in labels]
        rankings=(search(windows,query_rows,k,mode=mode) if windows
                  else [dict(id=q["id"],ranked=[],scores=[]) for q in labels])
        details=[];groups=defaultdict(list)
        for q,rank in zip(labels,rankings):
            recovered={sid for wid in rank["ranked"] for sid in window_map[wid]["segment_ids"]}
            fact_rows=[]
            for fact in q["facts"]:
                global_status=status(fact,set(indexed),texts)
                retrieved=status(fact,recovered,texts)
                if capture=="reference" and global_status!="retained":
                    raise ValueError("reference lacks a required annotated phrase")
                cause=("conflict_outside_context" if retrieved=="retained" and global_status=="conflicting" else
                       None if retrieved=="retained" else
                       "capture_fact_unavailable" if global_status!="retained" else "retrieval_missed_fact")
                fact_rows.append(dict(id=fact[0],global_status=global_status,retrieved=retrieved,
                                      attribution=cause))
            # Field named global in public report; avoid Python reserved keyword.
            for f in fact_rows:f["global"]=f.pop("global_status")
            detail=dict(id=q["id"],language=q["language"],location_hit=bool(recovered&q["relevant"]),
                        complete_facts=all(f["retrieved"]=="retained" for f in fact_rows),
                        facts=fact_rows,recovered_segments=sorted(recovered),ranked=rank["ranked"])
            details.append(detail);groups[q["language"]].append(detail)
        result[capture]=dict(windows=len(windows),summary=summarize(details),
                            by_language={lang:summarize(rs) for lang,rs in sorted(groups.items())},details=details)
    transitions=[]
    for a,b in zip(result["reference"]["details"],result["hypothesis"]["details"]):
        transitions.append(dict(id=a["id"],location_lost=a["location_hit"] and not b["location_hit"],
                                location_gained=not a["location_hit"] and b["location_hit"],
                                complete_facts_lost=a["complete_facts"] and not b["complete_facts"],
                                complete_facts_gained=not a["complete_facts"] and b["complete_facts"]))
    return dict(mode=mode,k=k,size=size,stride=stride,max_gap_ms=max_gap_ms,captures=result,transitions=transitions)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("segments");p.add_argument("queries")
    p.add_argument("--mode",choices=("word","char3"),default="word");p.add_argument("--k",type=int,default=2)
    p.add_argument("--size",type=int,default=1);p.add_argument("--stride",type=int,default=1)
    p.add_argument("--max-gap-ms",type=float,default=1000);a=p.parse_args()
    try:r=evaluate(read(a.segments),read(a.queries),a.mode,a.k,a.size,a.stride,a.max_gap_ms)
    except (OSError,ValueError,AttributeError,OverflowError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
