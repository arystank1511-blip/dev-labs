"""Check annotated critical phrase retention in saved ASR transcripts.

JSONL id,language,hypothesis,targets [{id,accepted:[strings],forbidden:[strings]}].
Match normalized NFKC/casefold/whitespace text with Unicode word boundaries;
punctuation stays significant; digit boundaries also exclude the interior
of simple decimal numbers. Accepted and forbidden variants are manually
supplied; report each target retained, missing or conflicting. This is
literal phrase matching, not entity recognition or semantic correctness.
"""
import argparse
from collections import defaultdict
import json
import re
import unicodedata
from bm25_search import read


def norm(s):
    if not isinstance(s,str):raise ValueError("string phrase required")
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())


def variants(items,required):
    if not isinstance(items,list) or required and not items:raise ValueError("phrase array required")
    out=[norm(s) for s in items]
    if any(not s for s in out) or len(out)!=len(set(out)):raise ValueError("unique nonempty variants required")
    return set(out)


def contains(text,phrase):
    left=r"(?<!\w)"+(r"(?<!\d[.,])" if phrase[0].isdigit() else "")
    right=r"(?!\w)"+(r"(?![.,]\d)" if phrase[-1].isdigit() else "")
    return re.search(left+re.escape(phrase)+right,text) is not None


def evaluate(rows):
    details=[];seen=set();groups=defaultdict(lambda:dict(targets=0,retained=0,missing=0,conflicting=0))
    for row in rows:
        key,lang,targets=row.get("id"),row.get("language"),row.get("targets")
        if (not isinstance(key,str) or not key.strip() or key in seen or
                not isinstance(lang,str) or not lang.strip() or not isinstance(targets,list) or not targets):
            raise ValueError("unique ID, language and targets required")
        seen.add(key);text=norm(row.get("hypothesis"));ids=set();checks=[]
        for target in targets:
            name=target.get("id")
            if not isinstance(name,str) or not name.strip() or name in ids:
                raise ValueError("unique target ID required")
            ids.add(name)
            accept=variants(target.get("accepted"),True);forbid=variants(target.get("forbidden"),False)
            if accept&forbid:raise ValueError("accepted and forbidden variants overlap")
            good=any(contains(text,v) for v in accept);bad=any(contains(text,v) for v in forbid)
            status="conflicting" if bad else "retained" if good else "missing"
            groups[lang]["targets"]+=1;groups[lang][status]+=1
            checks.append(dict(target_id=name,status=status,accepted_seen=good,forbidden_seen=bad))
        details.append(dict(id=key,language=lang,checks=checks))
    if not details:raise ValueError("empty transcript captures")
    totals={key:sum(g[key] for g in groups.values()) for key in ("targets","retained","missing","conflicting")}
    return dict(passed=totals["retained"]==totals["targets"],overall=totals,
                by_language=dict(sorted(groups.items())),details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rows");a=p.parse_args()
    try:r=evaluate(read(a.rows))
    except (OSError,ValueError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["passed"])


if __name__=="__main__":raise SystemExit(main())
