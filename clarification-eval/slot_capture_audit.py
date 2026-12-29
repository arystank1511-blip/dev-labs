"""Verify local-probe prediction completeness against its raw capture, never impute failures."""
import argparse
import json
from pathlib import Path

from local_probe import load_prompts, parse
from prompt_check import read_rows
from trace_summary import summarize


def audit(ids, trace, predictions):
    summary=summarize(ids,trace)
    expected={}
    failed=[]
    for key,row in trace.items():
        if "error" in row:
            failed.append({"id":key,"finish_reason":row.get("finish_reason")})
        else:
            try:
                expected[key]=parse(row["response"])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{key}: success trace is not parseable") from exc
    actual={key:row.get("predicted") for key,row in predictions.items()}
    if actual != expected:
        raise ValueError("predictions do not exactly match parsed successful traces")
    return {"complete":not failed,"failed_cases":failed,"transport":summary}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("prompts",type=Path)
    p.add_argument("capture",type=Path)
    args=p.parse_args()
    try:
        path=args.capture/"predictions.jsonl"
        predictions=read_rows(path) if path.read_text(encoding="utf-8").strip() else {}
        result=audit([key for key,_ in load_prompts(args.prompts)],read_rows(args.capture/"trace.jsonl"),predictions)
    except (ValueError, OSError, TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))
    return 0 if result["complete"] else 1


if __name__=="__main__":
    raise SystemExit(main())
