"""Compare paired capture reliability, retaining every attempted case."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from prompt_check import read_rows
from prompt_probe import parse
from trace_summary import summarize


def validate_capture(ids, trace, outputs):
    summarize(ids, trace)
    expected = {}
    for key, row in trace.items():
        if "error" not in row:
            try:
                expected[key] = parse(row["response"])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{key}: success trace has invalid prompt JSON") from exc
    observed = {key: row.get("prompt") for key, row in outputs.items()}
    if observed != expected:
        raise ValueError("outputs do not match successful trace responses")
    return expected.keys()


def compare(contracts, left_trace, left_outputs, right_trace, right_outputs):
    ids = list(contracts)
    if not ids:
        raise ValueError("no cases")
    left = validate_capture(ids, left_trace, left_outputs)
    right = validate_capture(ids, right_trace, right_outputs)
    groups = defaultdict(Counter)
    failures = []
    for key in ids:
        language = contracts[key].get("language")
        if language not in ("ru", "kk"):
            raise ValueError(f"{key}: language must be ru or kk")
        state = {(True, True): "both_valid", (False, False): "both_failed",
                 (True, False): "left_only", (False, True): "right_only"}[key in left, key in right]
        for name in ("overall", language):
            groups[name].update((state, "attempted"))
        if state != "both_valid":
            failures.append({"id": key, "language": language, "outcome": state,
                             "left_finish_reason": left_trace[key].get("finish_reason"),
                             "right_finish_reason": right_trace[key].get("finish_reason")})
    fields = ("attempted", "both_valid", "both_failed", "left_only", "right_only")
    return {"complete_pairs": len(left & right), "review_ready": len(left & right) == len(ids),
            "groups": {name: {field: counts[field] for field in fields} for name, counts in groups.items()},
            "failed_pairs": failures}


def read_outputs(path):
    return read_rows(path) if path.read_text(encoding="utf-8").strip() else {}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("contracts")
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    args = p.parse_args()
    try:
        report = compare(read_rows(args.contracts), read_rows(args.left / "trace.jsonl"),
                         read_outputs(args.left / "outputs.jsonl"), read_rows(args.right / "trace.jsonl"),
                         read_outputs(args.right / "outputs.jsonl"))
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["review_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
