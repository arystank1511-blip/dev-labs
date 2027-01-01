import argparse
import json
from strict_json import loads
from pathlib import Path


def load(path, fields, languages=None, pairs=None):
    cases = {}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = loads(line)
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
            if languages is not None:
                language = row.get("language")
                if not isinstance(language, str) or not language.strip():
                    raise ValueError("language must be a nonempty string")
                languages[key] = language.strip().lower()
            if pairs is not None:
                pair = row.get("pair")
                if not isinstance(pair, str) or not pair.strip():
                    raise ValueError("pair must be a nonempty string")
                pairs[key] = pair.strip()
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


def compare(expected, baseline, candidate):
    before, after = score(expected, baseline), score(expected, candidate)
    delta = {}
    for key in ("exact", "tp", "fp", "fn", "precision", "recall"):
        old, new = before[key], after[key]
        delta[key] = new - old if old is not None and new is not None else None
    transitions = {"fixed": [], "regressed": [], "changed_still_wrong": []}
    for key in sorted(expected):
        was_correct = baseline[key] == expected[key]
        is_correct = candidate[key] == expected[key]
        if not was_correct and is_correct:
            transitions["fixed"].append(key)
        elif was_correct and not is_correct:
            transitions["regressed"].append(key)
        elif not is_correct and baseline[key] != candidate[key]:
            transitions["changed_still_wrong"].append(key)
    return {"baseline": before, "candidate": after, "delta": delta,
            "transitions": transitions}


def language_breakdown(expected, predicted, languages, baseline=None):
    groups = {}
    for case_id, language in languages.items():
        groups.setdefault(language, []).append(case_id)
    output = {}
    for language, cases in sorted(groups.items()):
        gold = {key: expected[key] for key in cases}
        candidate = {key: predicted[key] for key in cases}
        if baseline is None:
            output[language] = score(gold, candidate)
        else:
            before = {key: baseline[key] for key in cases}
            output[language] = compare(gold, before, candidate)
    return output


def paired_breakdown(expected, predicted, languages, pairs):
    groups = {}
    for key in expected:
        pair, language = pairs[key], languages[key]
        members = groups.setdefault(pair, {})
        if language not in {"ru", "kk"}:
            raise ValueError(f"pair {pair!r} has unsupported language {language!r}")
        if language in members:
            raise ValueError(f"pair {pair!r} contains duplicate {language!r} cases")
        members[language] = key
    outcomes = {k: [] for k in ("both_exact", "ru_only", "kk_only", "neither_exact")}
    for pair, members in sorted(groups.items()):
        missing = {"ru", "kk"} - members.keys()
        if missing:
            raise ValueError(f"pair {pair!r} is missing {', '.join(sorted(missing))}")
        ru, kk = members["ru"], members["kk"]
        if expected[ru] != expected[kk]:
            raise ValueError(f"pair {pair!r} has different gold slots")
        outcome = {
            (True, True): "both_exact",
            (True, False): "ru_only",
            (False, True): "kk_only",
            (False, False): "neither_exact",
        }[(predicted[ru] == expected[ru], predicted[kk] == expected[kk])]
        outcomes[outcome].append(pair)
    return {"pairs": len(groups),
            "counts": {label: len(ids) for label, ids in outcomes.items()},
            "pair_ids": outcomes}



def main():
    ap = argparse.ArgumentParser(description="Score expected versus predicted clarification slots.")
    ap.add_argument("expected", type=Path)
    ap.add_argument("predicted", type=Path)
    ap.add_argument("--baseline", type=Path, help="Compare the candidate with this prediction file.")
    ap.add_argument("--by-language", action="store_true", help="Group scores by gold-case language.")
    ap.add_argument("--by-pair", action="store_true", help="Compare exact outcomes across RU/KK pairs.")
    ap.add_argument("--fail-on-regression", action="store_true",
                    help="Exit 1 if exact falls or missed/unneeded slots rise in any language.")
    args = ap.parse_args()
    if args.fail_on_regression and args.baseline is None:
        ap.error("--fail-on-regression requires --baseline")
    try:
        languages = {} if args.by_language or args.by_pair or args.fail_on_regression else None
        pairs = {} if args.by_pair else None
        expected = load(args.expected, "expected", languages, pairs)
        predicted = load(args.predicted, "predicted")
        baseline = load(args.baseline, "predicted") if args.baseline is not None else None
        result = score(expected, predicted) if baseline is None else compare(expected, baseline, predicted)
        if args.by_language or args.fail_on_regression:
            result["by_language"] = language_breakdown(expected, predicted, languages, baseline)
        if args.by_pair:
            after = paired_breakdown(expected, predicted, languages, pairs)
            if baseline is None:
                result["by_pair"] = after
            else:
                before = paired_breakdown(expected, baseline, languages, pairs)
                result["by_pair"] = {
                    "baseline": before,
                    "candidate": after,
                    "delta": {k: n - before["counts"][k] for k, n in after["counts"].items()},
                }
    except (OSError, ValueError) as exc:
        ap.exit(2, f"{exc}\n")
    if args.fail_on_regression:
        regressions = []
        for lang, comparison in result["by_language"].items():
            diff = comparison["delta"]
            for metric in ("exact", "fn", "fp"):
                worsened = diff[metric] < 0 if metric == "exact" else diff[metric] > 0
                if worsened:
                    regressions.append({"language": lang, "metric": metric, "delta": diff[metric]})
        result["regression_gate"] = {"passed": not regressions, "regressions": regressions}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.fail_on_regression and not result["regression_gate"]["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
