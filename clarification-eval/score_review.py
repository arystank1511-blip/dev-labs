"""Decode fixed A/B rubric scores against the separate blind-review key.

Scores JSONL: id, A and B, each with binary intent/actionability/retention.
Only decode after ratings have been fixed. Reports all-pass and criterion
counts, by language and overall; counts both-good and both-bad separately.
"""
import argparse
from collections import defaultdict
import json

from prompt_check import read_rows
from blind_review import validate_arms

CRITERIA = ("intent", "actionability", "retention")
ARMS = ("retain", "direct")


def summarize(key, scores, arms=ARMS):
    arms=validate_arms(arms)
    if key.keys() != scores.keys():
        raise ValueError("score IDs must exactly match key IDs")
    if not key:
        raise ValueError("empty review")
    groups = defaultdict(lambda: {
        "pairs": 0, "both_good": 0, "both_bad": 0, f"{arms[0]}_only":0, f"{arms[1]}_only":0,
        **{arm: {criterion: 0 for criterion in (*CRITERIA, "all_pass")} for arm in arms}
    })
    seen = set()
    group_by_form = any("form" in row for row in key.values())
    for row_id, mapping in key.items():
        language = mapping.get("language")
        case_id = mapping.get("case_id")
        if (language not in ("ru", "kk") or not ((mapping.get("A"), mapping.get("B")) in (arms, arms[::-1]))
                or not isinstance(case_id, str) or not case_id or case_id in seen):
            raise ValueError(f"{row_id}: invalid key")
        form = mapping.get("form")
        if group_by_form and form not in ("direct", "indirect"):
            raise ValueError(f"{row_id}: every form must be direct or indirect")
        seen.add(case_id)
        decoded = {}
        for label in ("A", "B"):
            score = scores[row_id].get(label)
            if (not isinstance(score, dict) or set(score) != set(CRITERIA)
                    or any(type(v) is not int or v not in (0, 1) for v in score.values())):
                raise ValueError(f"{row_id}: {label} requires binary scores for every criterion")
            decoded[mapping[label]] = {**score, "all_pass": int(all(score.values()))}
        group_names = ["overall", language]
        if group_by_form:
            group_names += [f"form:{form}", f"{language}:{form}"]
        for group in group_names:
            data = groups[group]
            data["pairs"] += 1
            for arm in arms:
                for criterion, value in decoded[arm].items():
                    data[arm][criterion] += value
            a, b = (decoded[arm]["all_pass"] for arm in arms)
            outcome = {(1, 1): "both_good", (0, 0): "both_bad",
                       (1, 0): f"{arms[0]}_only", (0, 1): f"{arms[1]}_only"}[a, b]
            data[outcome] += 1
    return dict(groups)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key")
    p.add_argument("scores")
    p.add_argument("--arms",nargs=2,default=ARMS,help="Two labels recorded in the hidden key")
    args = p.parse_args()
    try:
        report = summarize(read_rows(args.key), read_rows(args.scores),args.arms)
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
