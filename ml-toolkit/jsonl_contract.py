"""Audit streamed JSONL records against a small explicit field contract.

Schema JSON: {"id":"string","count":"integer","tags":"array"}.
Fields are required; --no-extra forbids additional fields. Diagnostics report
line and field names, not raw values. This is not full JSON Schema.
"""
import argparse
import json
import math

TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool,
         "array": list, "object": dict, "null": type(None)}


class DuplicateKey(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKey("duplicate object key")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("nonstandard JSON constant")


def verify(lines, schema, no_extra=False):
    if (not isinstance(schema, dict) or not schema or
            any(not isinstance(kind, str) or kind not in TYPES for kind in schema.values())):
        raise ValueError("nonempty schema with supported types required")
    total, invalid, errors = 0, 0, []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        total += 1
        try:
            row = json.loads(line, object_pairs_hook=unique_object,
                             parse_constant=reject_constant)
        except DuplicateKey:
            errors.append({"line": number, "problem": "duplicate object key"})
            invalid += 1
            continue
        except ValueError:
            errors.append({"line": number, "problem": "invalid JSON"})
            invalid += 1
            continue
        if not isinstance(row, dict):
            errors.append({"line": number, "problem": "object required"})
            invalid += 1
            continue
        missing = sorted(schema.keys() - row.keys())
        extra = sorted(row.keys() - schema.keys()) if no_extra else []
        bad_types = sorted(k for k, kind in schema.items() if k in row and
                           not ((type(row[k]) is int or type(row[k]) is float and math.isfinite(row[k])) if kind == "number"
                                else type(row[k]) is TYPES[kind]))
        if missing or extra or bad_types:
            invalid += 1
            errors.append(dict(line=number, missing=missing, extra=extra, wrong_type=bad_types))
    if not total:
        raise ValueError("empty data")
    return dict(total=total, invalid=invalid, errors=errors)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("schema")
    p.add_argument("--no-extra", action="store_true")
    args = p.parse_args()
    try:
        with open(args.jsonl, encoding="utf-8") as f, open(args.schema, encoding="utf-8") as s:
            report = verify(f, json.load(s, object_pairs_hook=unique_object,
                                              parse_constant=reject_constant), args.no_extra)
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, indent=2))
    return int(bool(report["invalid"]))


if __name__ == "__main__":
    raise SystemExit(main())
