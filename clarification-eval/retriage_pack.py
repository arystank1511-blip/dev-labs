"""Export only complete handoffs as label-free requests for a second triage.

Preserve the original request and explicit responses as structured JSON in
the user message. Exclude incomplete cases, retaining their state separately.
This is a transport contract, not an evaluated prompt-policy gain.
"""
import argparse
import hashlib
import json
from strict_json import loads
from pathlib import Path

from local_probe import VOCAB
from prepare import write_jsonl

STATES=("review_missing_prediction","waiting_for_answers","ready_for_retriage")


def pack(handoff):
    if handoff.get("retriage_required") is not True or not isinstance(handoff.get("rows"),list) or not handoff["rows"]:
        raise ValueError("expected a nonempty structured re-triage handoff")
    prompts=[]
    manifest=[]
    seen=set()
    for row in handoff["rows"]:
        key=row.get("id")
        lang,brief,state=(row.get(k) for k in ("language","original_brief","state"))
        answers,missing=(row.get(k) for k in ("user_responses","missing_slots"))
        if (not isinstance(key,str) or not key.strip() or key in seen or lang not in ("ru","kk")
                or not isinstance(brief,str) or not brief.strip() or state not in STATES or
                not isinstance(answers,dict) or not isinstance(missing,list) or
                any(k not in VOCAB for k in list(answers)+missing) or len(set(missing))!=len(missing)
                or set(answers)&set(missing)):
            raise ValueError("malformed or duplicate handoff row")
        seen.add(key)
        for slot,response in answers.items():
            if not isinstance(response,dict):
                raise ValueError(f"{key}/{slot}: invalid response")
            kind=response.get("kind")
            if kind=="delegated" and set(response)=={"kind"}:
                continue
            if (kind in ("value","placeholder") and set(response)=={"kind","value"}
                    and isinstance(response["value"],str) and response["value"].strip()):
                continue
            raise ValueError(f"{key}/{slot}: invalid response kind")
        if ((state=="ready_for_retriage" and missing) or (state=="waiting_for_answers" and not missing)
                or (state=="review_missing_prediction" and (answers or missing))):
            raise ValueError(f"{key}: inconsistent handoff state")
        digest=None
        if state=="ready_for_retriage":
            text=json.dumps({"original_request":brief,"explicit_user_responses":answers},
                            ensure_ascii=False,sort_keys=True,separators=(",",":"))
            prompts.append({"id":key,"brief":text})
            digest=hashlib.sha256(text.encode("utf-8")).hexdigest()
        manifest.append({"id":key,"state":state,"answered_slots":sorted(answers),
                         "missing_slots":sorted(missing),"prompt_sha256":digest})
    return prompts,manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("handoff",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        handoff=loads(args.handoff.read_text(encoding="utf-8"))
        prompts,manifest=pack(handoff)
        languages={row["id"]:row["language"] for row in handoff["rows"]}
        args.output.mkdir()
        write_jsonl(args.output/"prompts.jsonl",prompts)
        write_jsonl(args.output/"requests.jsonl",({**row,"language":languages[row["id"]]} for row in prompts))
        write_jsonl(args.output/"manifest.jsonl",manifest)
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"exported":len(prompts),"excluded":len(manifest)-len(prompts)}))
    return 0 if len(prompts)==len(manifest) else 1


if __name__=="__main__":
    raise SystemExit(main())
