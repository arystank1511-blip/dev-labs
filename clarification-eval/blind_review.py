"""Build a paired review sheet and a separate answer key from complete captures."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from random import Random

from prompt_check import check, read_rows


def build(contracts, briefs, retain, direct, seed):
    # Enforce completeness and valid texts; failing the retention check
    # does not exclude an output from review.
    for outputs in (retain, direct):
        check(contracts, outputs, briefs)
    groups = defaultdict(list)
    for case_id, contract in sorted(contracts.items()):
        groups[contract["language"]].append(case_id)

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
        arms = [("retain", retain[case_id]["prompt"]), ("direct", direct[case_id]["prompt"])]
        if order[case_id]:
            arms.reverse()
        review_id = f"review-{index:03}"
        sheet.append({"id": review_id, "brief": briefs[case_id]["brief"],
                      "A": arms[0][1], "B": arms[1][1]})
        key.append({"id": review_id, "case_id": case_id,
                    "language": contracts[case_id]["language"],
                    "A": arms[0][0], "B": arms[1][0]})
    return sheet, key


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("contracts", "briefs", "retain", "direct", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    try:
        sheet, key = build(*(read_rows(getattr(args, arg)) for arg in
                             ("contracts", "briefs", "retain", "direct")), args.seed)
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
