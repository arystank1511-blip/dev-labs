"""Check a local session snapshot against its manifest and derived handoff.

Detect accidental edits, missing/extra files and inconsistent derived
re-triage content. A manifest is not an authenticated signature.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from retriage_pack import pack
from session_snapshot import sha,jsonl
from strict_json import loads

REQUIRED={
    "review-queue.jsonl","review.html","reviewed-predictions.jsonl","answer-queue.jsonl",
    "handoff.json","retriage/prompts.jsonl","retriage/requests.jsonl",
    "retriage/manifest.jsonl","summary.json",
}
OPTIONAL={"answer.html"}


def audit(root):
    manifest_path=root/"snapshot-manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ValueError("missing or linked snapshot manifest")
    manifest=loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest,dict) or set(manifest)!={"format","files"} or manifest["format"]!="clarification-session-v1":
        raise ValueError("invalid snapshot manifest")
    entries=manifest["files"]
    if not isinstance(entries,dict) or not REQUIRED<=entries.keys() or entries.keys()-(REQUIRED|OPTIONAL):
        raise ValueError("invalid manifest file set")
    for path,entry in entries.items():
        if (not isinstance(entry,dict) or set(entry)!={"bytes","sha256"} or
                type(entry["bytes"]) is not int or entry["bytes"]<0 or
                not isinstance(entry["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",entry["sha256"])):
            raise ValueError(f"{path}: invalid manifest entry")
    found={}
    unsafe=[]
    for path in root.rglob("*"):
        name=path.relative_to(root).as_posix()
        if path.is_symlink():
            unsafe.append(name)
        elif path.is_file() and name!="snapshot-manifest.json":
            found[name]=path
    missing=sorted(entries.keys()-found.keys())
    extra=sorted(found.keys()-entries.keys())
    changed=[]
    for name in sorted(entries.keys()&found.keys()):
        data=found[name].read_bytes()
        if entries[name]!={"bytes":len(data),"sha256":sha(data)}:
            changed.append(name)
    structural=[]
    if not (missing or extra or changed or unsafe):
        handoff=loads(found["handoff.json"].read_text(encoding="utf-8"))
        prompts,rows=pack(handoff)
        languages={r["id"]:r["language"] for r in handoff["rows"]}
        expected={"retriage/prompts.jsonl":jsonl(prompts),
                  "retriage/requests.jsonl":jsonl({**r,"language":languages[r["id"]]} for r in prompts),
                  "retriage/manifest.jsonl":jsonl(rows)}
        structural.extend(name for name,value in expected.items() if found[name].read_bytes()!=value)
        summary=loads(found["summary.json"].read_text(encoding="utf-8"))
        states=dict(Counter(r["state"] for r in handoff["rows"]))
        pending=[r["id"] for r in handoff["rows"] if r["state"]=="review_missing_prediction"]
        if summary!={"advisory_only":True,"execution_authorized":False,"cases":len(rows),
                     "reviewed":len(rows)-len(pending),"pending_review":pending,
                     "states":states,"retriage_prompts":len(prompts)}:
            structural.append("summary.json")
        has_questions=bool(found["answer-queue.jsonl"].read_text(encoding="utf-8").strip())
        if has_questions!=("answer.html" in found):
            structural.append("answer.html")
    return {"valid":not (missing or extra or changed or unsafe or structural),
            "missing":missing,"extra":extra,"changed":changed,"unsafe_links":sorted(unsafe),
            "inconsistent":sorted(structural),"authentication_verified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    args=p.parse_args()
    try:
        result=audit(args.snapshot)
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(result,indent=2))
    return 0 if result["valid"] else 1


if __name__=="__main__":
    raise SystemExit(main())
