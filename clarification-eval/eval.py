import argparse
import json
from pathlib import Path


def load(path, fields):
    cases = {}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("expected an object")
            key = row.get("id")
            if not isinstance(key, str) or not key.strip() or key in cases:
                raise ValueError("invalid or duplicate id")
            value = row.get(fields)
            if not isinstance(value, list) or any(
                not isinstance(v, str) or not v.strip() for v in value
            ) or len(set(value)) != len(value):
                raise ValueError(f"{fields} must contain unique nonempty strings")
            cases[key] = set(value)
        except ValueError as exc:
            raise ValueError(f"{path}:{lineno}: {exc}") from exc
    if not cases:
        raise ValueError(f"{path}: no cases")
    return cases


def score(expected, predicted):
    missing = sorted(expected.keys() - predicted.keys())
    extra = sorted(predicted.keys() - expected.keys())
    if missing or extra:
        raise ValueError(f"case IDs differ: missing={missing}; extra={extra}")
    tp = fp = fn = exact = 0
    errors = []
    for key in sorted(expected):
        e, p = expected[key], predicted[key]
        tp += len(e & p)
        fp += len(p - e)
        fn += len(e - p)
        exact += e == p
        if e != p:
            errors.append({"id": key, "missed": sorted(e-p), "unneeded": sorted(p-e)})
    return {"cases": len(expected), "exact": exact, "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp+fp) if tp+fp else None,
            "recall": tp / (tp+fn) if tp+fn else None,
            "errors": errors}


def main():
    ap = argparse.ArgumentParser(description="Score expected versus predicted clarification slots.")
    ap.add_argument("expected", type=Path)
    ap.add_argument("predicted", type=Path)
    args = ap.parse_args()
    try:
        result = score(load(args.expected, "expected"), load(args.predicted, "predicted"))
    except (OSError, ValueError) as exc:
        ap.exit(2, f"{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
