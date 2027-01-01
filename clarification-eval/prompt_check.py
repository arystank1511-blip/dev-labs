"""Check literal retention and unexpected dates in final prompts."""
import argparse
from collections import defaultdict
import json
from strict_json import loads
from pathlib import Path
import re
import sys
import unicodedata

# Conservative bracket tokens: one or more word characters, with optional
# interior spaces or hyphens. Inline/reference Markdown links are excluded.
PLACEHOLDER = re.compile(r"(?<![\w\[])\[[^\W\d_][\w]*(?:[ -][\w]+)*\](?![\w\]\(\[])",
                         re.UNICODE)

ISO_DATE = re.compile(r"(?<!\w)[0-9]{4}-[0-9]{2}-[0-9]{2}(?!\w)")


DAY = r"(?:0?[1-9]|[12][0-9]|3[01])"
MONTH = r"(?:0?[1-9]|1[0-2])"
RU_MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
KK_MONTHS = "қаңтар ақпан наурыз сәуір мамыр маусым шілде тамыз қыркүйек қазан қараша желтоқсан".split()
KK_GENITIVE = (
    "қаңтардың ақпанның наурыздың сәуірдің мамырдың маусымның шілденің "
    "тамыздың қыркүйектің қазанның қарашаның желтоқсанның"
).split()
MONTH_FORMS = {}
for month, (ru, kk, genitive) in enumerate(zip(RU_MONTHS, KK_MONTHS, KK_GENITIVE), 1):
    for word in (ru, kk, genitive, *(kk + suffix for suffix in
                                     ("да", "де", "та", "те", "ға", "ге", "қа", "ке"))):
        MONTH_FORMS[word] = month

MONTH_WORDS = "|".join(sorted(MONTH_FORMS, key=lambda word: (-len(word), word)))
LOCAL_DATES = (
    re.compile(rf"(?<!\w)(?P<day>{DAY})(?:-(?:го|е))?[^\S\r\n]+"
               rf"(?P<month_word>{MONTH_WORDS})(?!\w)", re.IGNORECASE),
    re.compile(rf"(?<![\w.])(?P<day>{DAY})\.(?P<month>{MONTH})\."
               rf"(?P<year>[0-9]{{4}})(?!\w)"),
    # Kazakh month-first dates, e.g. қаңтардың 18-і.
    re.compile(rf"(?<!\w)(?P<month_word>{'|'.join(KK_GENITIVE)})"
               rf"[^\S\r\n]+(?P<day>{DAY})-(?:і|ы|інде|ында|не|на)(?!\w)",
               re.IGNORECASE),
)
YEAR_BEFORE = re.compile(r"(?<!\w)([0-9]{4})[^\S\r\n]+жылғы[^\S\r\n]+$", re.IGNORECASE)
YEAR_AFTER = re.compile(
    r"^[^\S\r\n]+([0-9]{4})(?:[^\S\r\n]+(?:года|г\.|жылы|жыл)(?!\w)|(?=$|[.,;:!?)]))",
    re.IGNORECASE,
)


def local_date_matches(prompt):
    for pattern in LOCAL_DATES:
        yield from pattern.finditer(prompt)


def local_date_mentions(prompt):
    return sorted({m[0] for m in local_date_matches(prompt)})


def local_date_conflicts(prompt, allowed_dates):
    """Flag differing recognized date mentions, not their semantic role."""
    expected = [tuple(map(int, value.split("-"))) for value in allowed_dates]
    conflicts = set()
    for match in local_date_matches(prompt):
        parts = match.groupdict()
        day = int(parts["day"])
        month = (int(parts["month"]) if parts.get("month") else
                 MONTH_FORMS[parts["month_word"].lower()])
        start, end = match.span()
        years = set()
        if parts.get("year"):
            years.add(int(parts["year"]))
        else:
            before = YEAR_BEFORE.search(prompt[:start])
            after = YEAR_AFTER.match(prompt[end:])
            if before:
                years.add(int(before[1]))
                start = before.start()
            if after:
                years.add(int(after[1]))
                end += after.end()
        # A missing year permits a match on month/day only. When a year
        # appears, it must agree too. Do not infer a year from unrelated text.
        if not any((em, ed) == (month, day) and (not years or years == {ey})
                   for ey, em, ed in expected):
            conflicts.add(prompt[start:end])
    return sorted(conflicts)


def read_rows(path):
    rows = {}
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = loads(line)
        except ValueError as error:
            raise ValueError(f"{path}:{number}: {error}") from error
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not key.strip() or key in rows:
            raise ValueError(f"{path}:{number}: invalid or duplicate id")
        rows[key] = row
    if not rows:
        raise ValueError(f"{path}: no records")
    return rows


OUTER_FENCE = re.compile(
    r"(?P<fence>`{3,}|~{3,})[^`~\r\n]*\r?\n(?P<body>.*?)\r?\n(?P=fence)",
    re.DOTALL,
)


def normalized_rewrite(text):
    """Ignore one enclosing Markdown fence, whitespace and canonical Unicode form."""
    text = unicodedata.normalize("NFC", text.strip())
    match = OUTER_FENCE.fullmatch(text)
    if match and not any(
        line.lstrip().startswith(match["fence"]) for line in match["body"].splitlines()
    ):
        text = match["body"]
    return " ".join(text.split())


def check(contracts, outputs, briefs=None):
    if contracts.keys() != outputs.keys():
        raise ValueError(
            f"missing outputs: {sorted(contracts.keys() - outputs.keys())}; "
            f"unexpected outputs: {sorted(outputs.keys() - contracts.keys())}"
        )
    by_language = defaultdict(lambda: {"passed": 0, "total": 0})
    if briefs is not None and contracts.keys() != briefs.keys():
        raise ValueError(
            f"missing briefs: {sorted(contracts.keys() - briefs.keys())}; "
            f"unexpected briefs: {sorted(briefs.keys() - contracts.keys())}"
        )
    echo_by_language = defaultdict(lambda: {"echoes": 0, "total": 0})
    echo_ids = []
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
        if briefs is not None:
            brief = briefs[key].get("brief")
            if not isinstance(brief, str) or not brief.strip():
                raise ValueError(f"{key}: brief must be a nonempty string")
            echo_by_language[language]["total"] += 1
            normalized_brief = normalized_rewrite(brief)
            if normalized_brief and normalized_brief == normalized_rewrite(prompt):
                echo_ids.append(key)
                echo_by_language[language]["echoes"] += 1
        forbid_local_dates = row.get("forbid_local_dates", False)
        if not isinstance(forbid_local_dates, bool):
            raise ValueError(f"{key}: forbid_local_dates must be a boolean")
        check_local_conflicts = row.get("check_local_conflicts", False)
        if not isinstance(check_local_conflicts, bool):
            raise ValueError(f"{key}: check_local_conflicts must be a boolean")
        allowed_dates = set(ISO_DATE.findall(" ".join(required)))
        if check_local_conflicts and (forbid_local_dates or not allowed_dates):
            raise ValueError(f"{key}: check_local_conflicts needs an ISO requirement and no local-date ban")
        local_dates = local_date_mentions(prompt) if forbid_local_dates else []
        conflicts = local_date_conflicts(prompt, allowed_dates) if check_local_conflicts else []
        check_placeholders = row.get("check_placeholders", False)
        if not isinstance(check_placeholders, bool):
            raise ValueError(f"{key}: check_placeholders must be a boolean")
        found_placeholders = set(PLACEHOLDER.findall(prompt))
        allowed_placeholders = set(PLACEHOLDER.findall(" ".join(required)))
        extra_placeholders = sorted(found_placeholders - allowed_placeholders) if check_placeholders else []
        found_dates = set(ISO_DATE.findall(prompt))
        unexpected = sorted(found_dates - allowed_dates)
        missing = [
            value for value in required
            if (value not in found_dates if ISO_DATE.fullmatch(value) else
                value not in found_placeholders if check_placeholders and PLACEHOLDER.fullmatch(value) else
                value not in prompt)
        ]
        by_language[language]["total"] += 1
        if missing or unexpected or local_dates or conflicts or extra_placeholders:
            failures.append({
                "id": key, "language": language,
                "missing_literals": missing, "unexpected_iso_dates": unexpected,
                **({"unexpected_local_dates": local_dates} if forbid_local_dates else {}),
                **({"conflicting_local_dates": conflicts} if check_local_conflicts else {}),
                **({"unexpected_placeholders": extra_placeholders} if check_placeholders else {}),
            })
        else:
            by_language[language]["passed"] += 1
    return {
        "passed": len(contracts) - len(failures), "total": len(contracts),
        "by_language": dict(by_language), "failures": failures,
        **({"echo": {"count": len(echo_ids), "total": len(contracts),
                     "by_language": dict(echo_by_language), "ids": sorted(echo_ids)}}
           if briefs is not None else {}),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contracts", help="JSONL: id, language, required")
    parser.add_argument("outputs", help="JSONL: id, prompt")
    parser.add_argument("--briefs", help="Optional JSONL: id, brief; enables echo diagnostics")
    args = parser.parse_args(argv)
    try:
        report = check(read_rows(args.contracts), read_rows(args.outputs),
                       read_rows(args.briefs) if args.briefs is not None else None)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
