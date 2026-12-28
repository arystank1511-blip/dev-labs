"""Conservative support decision over ranked, manually labeled evidence.

Source rows require family/platform/version/state/action; request rows
require id/family/platform/version/ranked. A separate action catalog declares
explain, confirm or escalate. No recommendation is executed. Missing scope,
retired sources, unknown actions and conflicting matches fail closed. This
uses supplied metadata, not automatic symptom extraction or access control.
"""
import argparse
import json

from bm25_search import read


def label(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("nonempty string required")
    return value


def version(value):
    if value is not None and (type(value) is not int or value<1):
        raise ValueError("version must be a positive integer or null")
    return value


def platform(value, source=False):
    allowed=("desktop","mobile","any") if source else ("desktop","mobile",None)
    if value not in allowed:
        raise ValueError("unsupported platform")
    return value


def decide(corpus, actions, requests):
    policies={}
    for item in actions:
        key=label(item.get("id"))
        if key in policies or item.get("disposition") not in ("explain","confirm","escalate"):
            raise ValueError("unique action ID and valid disposition required")
        policies[key]=(item["disposition"],label(item.get("description")))
    docs={}
    for d in corpus:
        key=label(d.get("id"))
        if key in docs or d.get("state") not in ("active","retired") or d.get("action") not in policies or d.get("version") is None:
            raise ValueError("unique source, declared action, version and state required")
        docs[key]=(label(d.get("family")),platform(d.get("platform"),True),version(d.get("version")),d["state"],d["action"])
    if not docs or not policies:
        raise ValueError("nonempty source and action catalog required")
    rows=[];seen=set()
    for req in requests:
        key,family=label(req.get("id")),label(req.get("family"))
        p,v=platform(req.get("platform")),version(req.get("version"))
        ranked=req.get("ranked")
        if key in seen or not isinstance(ranked,list) or any(not isinstance(i,str) or i not in docs for i in ranked) or len(ranked)!=len(set(ranked)):
            raise ValueError("unique requests and known distinct ranked IDs required")
        seen.add(key);matching={};excluded={}
        for doc in ranked:
            df,dp,dv,state,action=docs[doc]
            reasons=[]
            if df!=family:reasons.append("wrong_family")
            if p is None or v is None:reasons.append("missing_scope")
            if p is not None and dp not in (p,"any"):reasons.append("wrong_platform")
            if v is not None and dv!=v:reasons.append("wrong_version")
            if state!="active":reasons.append("retired")
            if reasons:excluded[doc]=reasons
            else:matching.setdefault(action,[]).append(doc)
        choice=None;explanation=None
        if p is None or v is None:status="clarify"
        elif len(matching)>1:status="conflict"
        elif not matching:status="unknown"
        else:
            choice=next(iter(matching))
            status,explanation=policies[choice]
        rows.append(dict(id=key,decision=status,action=choice,description=explanation,
                         evidence=matching,excluded=excluded,executed=False))
    if not rows:raise ValueError("no requests")
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("corpus","actions","requests"):p.add_argument(name)
    a=p.parse_args()
    try:rows=decide(read(a.corpus),read(a.actions),read(a.requests))
    except (OSError,ValueError,AttributeError,TypeError) as exc:p.exit(2,f"{exc}\n")
    for row in rows:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
