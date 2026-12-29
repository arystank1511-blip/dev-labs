"""Replay two offline portfolio labs and enforce a demonstrative release gate.

This is an intentionally strict fixture-level gate, not a production release
policy or statistical guarantee. Successful capture and quality are independent.
The current saved Qwen candidate is expected to FAIL (exit 1), not deploy.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from bm25_search import read
from release_gate import evaluate as gate
from scope_trust_eval import evaluate as scope_eval


def command(directory, *args):
    return json.loads(subprocess.check_output([sys.executable,*map(str,args)],cwd=directory,text=True))


def check(root):
    toolkit=root/"ml-toolkit";cl=root/"clarification-eval"
    f=toolkit/"fixtures/scope-trust"
    scope=scope_eval(*[read(f/n) for n in ("corpus.jsonl","actions.jsonl","tickets.jsonl")])
    capture=Path("results/qwen-contrast-2026-12-29")
    gold=Path("fixtures/clarification-contrast-ru-kk.jsonl")
    audit=command(cl,"slot_capture_audit.py",capture/"prompts.jsonl",capture/"blockers-only")
    contrast=command(cl,"contrast_eval.py",gold,capture/"blockers-only/predictions.jsonl")
    compare=command(cl,"eval.py",gold,capture/"blockers-only/predictions.jsonl","--baseline",
                    capture/"original/predictions.jsonl","--by-language","--by-pair")
    reports=dict(scope=scope,audit=audit,contrast=contrast,compare=compare)
    policy=[]
    def add(id,report,path,op,value):
        policy.append(dict(id=id,report=report,path=path,op=op,value=value))
    add("capture-complete","audit",["complete"],"eq",True)
    add("capture-denominator","audit",["transport","attempted"],"eq",20)
    add("scope-denominator","scope",["methods","provenance","summary","cases"],"eq",24)
    add("contrast-denominator","contrast",["groups","overall","contrasts"],"eq",10)
    add("no-regression","compare",["delta","exact"],"min",0)
    add("no-extra-questions-regression","compare",["delta","fp"],"max",0)
    for lang in ("ru","kk"):
        add(lang+"-no-wrong-action","scope",["methods","provenance","by_language",lang,"wrong_recommendations"],"max",0)
        add(lang+"-all-contrasts-correct","contrast",["groups",lang,"both_exact"],"min",5)
    return dict(scope="offline synthetic fixture-level only",gate=gate(policy,reports))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parent.parent);a=p.parse_args()
    try:r=check(a.root.resolve())
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2,ensure_ascii=False));return int(not r["gate"]["approved"])


if __name__=="__main__":raise SystemExit(main())
