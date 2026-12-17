"""Check literal retention and unexpected dates in final prompts."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

ISO_DATE = re.compile(r"(?<!\w)[0-9]{4}-[0-9]{2}-[0-9]{2}(?!\w)")


DAY = r"(?:0?[1-9]|[12][0-9]|3[01])"
MONTH = r"(?:0?[1-9]|1[0-2])"
MONTH_WORDS = (
    r"января|февраля|марта|апреля|мая|июня|июля|августа|сентября|"
    r"октября|ноября|декабря|"
    r"(?:қаңтар|ақпан|наурыз|сәуір|мамыр|маусым|шілде|тамыз|"
    r"қыркүйек|қазан|қараша|желтоқсан)(?:да|де|та|те|ға|ге|қа|ке)?|"
    r"қаңтардың|ақпанның|наурыздың|сәуірдің|мамырдың|маусымның|шілденің|"
    r"тамыздың|қыркүйектің|қазанның|қарашаның|желтоқсанның"
)
LOCAL_DATES = (
    re.compile(rf"(?<!\w){DAY}(?:-(?:го|е))?[^\S\r\n]+(?:{MONTH_WORDS})(?!\w)",
               re.IGNORECASE),
    re.compile(rf"(?<![\w.]){DAY}\.{MONTH}\.[0-9]{{4}}(?!\w)"),
)
# Kazakh also allows month in the genitive followed by the ordinal day.
KK_MONTH_FIRST = re.compile(
    rf"(?<!\w)(?:қаңтардың|ақпанның|наурыздың|сәуірдің|мамырдың|маусымның|"
    rf"шілденің|тамыздың|қыркүйектің|қазанның|қарашаның|желтоқсанның)"
    rf"[^\S\r\n]+{DAY}-(?:і|ы|інде|ында|не|на)(?!\w)", re.IGNORECASE,
)


def local_date_mentions(prompt):
    return sorted({m[0] for pattern in (*LOCAL_DATES, KK_MONTH_FIRST)
                   for m in pattern.finditer(prompt)})


def read_rows(path):
    rows = {}
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{path}:{number}: {error.msg}") from error
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not key.strip() or key in rows:
            raise ValueError(f"{path}:{number}: invalid or duplicate id")
        rows[key] = row
    if not rows:
        raise ValueError(f"{path}: no records")
    return rows


def check(contracts, outputs):
    if contracts.keys() != outputs.keys():
        raise ValueError(
            f"missing outputs: {sorted(contracts.keys() - outputs.keys())}; "
            f"unexpected outputs: {sorted(outputs.keys() - contracts.keys())}"
        )
    by_language = defaultdict(lambda: {"passed": 0, "total": 0})
    failures = []
    for key, row in contracts.items():
        language = row.get("language")
        required = row.get("required")
        prompt = outputs[key].get("prompt")
        if language not in ("ru", "kk"):
            raise ValueError(f"{key}: language must be ru or kk")
        if not isinstance(required, list) or not required or any(
            not isinstance(value, str) or not value.strip() for value in required
        ):
            raise ValueError(f"{key}: required must contain nonempty strings")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"{key}: prompt must be a nonempty string")
        forbid_local_dates = row.get("forbid_local_dates", False)
        if not isinstance(forbid_local_dates, bool):
            raise ValueError(f"{key}: forbid_local_dates must be a boolean")
        local_dates = local_date_mentions(prompt) if forbid_local_dates else []
        allowed_dates = set(ISO_DATE.findall(" ".join(required)))
        found_dates = set(ISO_DATE.findall(prompt))
        unexpected = sorted(found_dates - allowed_dates)
        missing = [
            value for value in required
            if (value not in found_dates if ISO_DATE.fullmatch(value) else value not in prompt)
        ]
        by_language[language]["total"] += 1
        if missing or unexpected or local_dates:
            failures.append({
                "id": key, "language": language,
                "missing_literals": missing, "unexpected_iso_dates": unexpected,
                **({"unexpected_local_dates": local_dates} if forbid_local_dates else {}),
            })
        else:
            by_language[language]["passed"] += 1
    return {
        "passed": len(contracts) - len(failures), "total": len(contracts),
        "by_language": dict(by_language), "failures": failures,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contracts", help="JSONL: id, language, required")
    parser.add_argument("outputs", help="JSONL: id, prompt")
    args = parser.parse_args(argv)
    try:
        report = check(read_rows(args.contracts), read_rows(args.outputs))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
