"""Build a paired review sheet and a separate answer key from complete captures."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from random import Random

from prompt_check import check, read_rows


def validate_arms(arms):
    if (len(arms)!=2 or arms[0]==arms[1] or any(
            not isinstance(x,str) or not re.fullmatch(r"[a-z][a-z0-9_-]*",x)
            or x in {"pairs","both_good","both_bad"} or x.endswith("_only") for x in arms)):
        raise ValueError("two distinct simple policy names required")
    return tuple(arms)


def build(contracts, briefs, retain, direct, seed, arms=("retain","direct")):
    names=validate_arms(arms)
    # Enforce completeness and valid texts; failing the retention check
    # does not exclude an output from review.
    for outputs in (retain, direct):
        check(contracts, outputs, briefs)
    group_by_form = any("form" in contract for contract in contracts.values())
    groups = defaultdict(list)
    for case_id, contract in sorted(contracts.items()):
        if group_by_form and contract.get("form") not in ("direct", "indirect"):
            raise ValueError(f"{case_id}: every form must be direct or indirect")
        groups[(contract["language"], contract.get("form"))].append(case_id)

    rng = Random(seed)
    order = {}
    for cases in groups.values():
        rng.shuffle(cases)
        swap = rng.randrange(2)
        order.update((case_id, (i + swap) % 2) for i, case_id in enumerate(cases))
    cases = sorted(contracts)
    rng.shuffle(cases)
    sheet, key = [], []
    for index, case_id in enumerate(cases, 1):
        arms = [(names[0], retain[case_id]["prompt"]), (names[1], direct[case_id]["prompt"])]
        if order[case_id]:
            arms.reverse()
        review_id = f"review-{index:03}"
        sheet.append({"id": review_id, "brief": briefs[case_id]["brief"],
                      "A": arms[0][1], "B": arms[1][1]})
        key.append({"id": review_id, "case_id": case_id,
                    "language": contracts[case_id]["language"],
                    "A": arms[0][0], "B": arms[1][0],
                    **({"form": contracts[case_id]["form"]} if group_by_form else {})})
    return sheet, key


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("contracts", "briefs", "retain", "direct", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--arms",nargs=2,default=("retain","direct"),help="Labels of the two captures in argument order")
    args = parser.parse_args(argv)
    try:
        sheet, key = build(*(read_rows(getattr(args, arg)) for arg in
                             ("contracts", "briefs", "retain", "direct")), args.seed, args.arms)
        args.output.mkdir()
        for name, rows in (("review.jsonl", sheet), ("key.jsonl", key)):
            with (args.output / name).open("x", encoding="utf-8") as file:
                for row in rows:
                    print(json.dumps(row, ensure_ascii=False), file=file)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(sheet)} review pairs. Share review.jsonl only; retain key.jsonl separately.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
