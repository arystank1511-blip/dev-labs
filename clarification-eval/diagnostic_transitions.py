"""Join paired deterministic diagnostics by case, without a quality score."""
import argparse
import json
from collections import Counter, defaultdict

from clause_evidence import inspect as clauses
from language_surface import inspect as language
from prompt_check import check, read_rows


def snapshot(contracts, clause_contracts, briefs, outputs):
    literal = check(contracts, outputs, briefs)
    if clause_contracts.keys() != contracts.keys():
        raise ValueError("clause and literal contract IDs must match")
    if any(clause_contracts[k].get("language") != contracts[k].get("language") for k in contracts):
        raise ValueError("clause and literal contract languages must match")
    failed = {row["id"] for row in literal["failures"]}
    echoes = set(literal["echo"]["ids"])
    evidence = {r["id"]: r for r in clauses(clause_contracts, outputs)["rows"]}
    lang = {r["id"]: r for r in language(contracts, briefs, outputs)["rows"]}
    return {key: {"literal_pass": key not in failed, "echo": key in echoes,
                  "surface_matches": sorted(evidence[key]["matches"]),
                  "missing_surface_evidence": sorted(evidence[key]["missing_surface_evidence"]),
                  "orthography_flag": lang[key]["flagged"]}
            for key in contracts}


def compare(contracts, clause_contracts, briefs, left, right):
    a, b = (snapshot(contracts, clause_contracts, briefs, outputs) for outputs in (left, right))
    groups = defaultdict(Counter)
    rows = []
    for key, contract in contracts.items():
        form = contract.get("form")
        if form not in ("direct", "indirect"):
            raise ValueError(f"{key}: explicit form required")
        before, after = a[key], b[key]
        gained = sorted(set(after["surface_matches"]) - set(before["surface_matches"]))
        lost = sorted(set(before["surface_matches"]) - set(after["surface_matches"]))
        flags = []
        if after["literal_pass"] and after["missing_surface_evidence"]:
            flags.append("right_literal_pass_with_missing_surface_evidence")
        if form == "indirect" and after["echo"]:
            flags.append("right_indirect_echo")
        if after["orthography_flag"]:
            flags.append("right_orthography_flag")
        observed = {"id": key, "language": contract["language"], "form": form,
                    "left": before, "right": after, "gained_surface_matches": gained,
                    "lost_surface_matches": lost, "review_flags": flags}
        rows.append(observed)
        counts = {"cases": 1, "literal_false_to_true": int(not before["literal_pass"] and after["literal_pass"]),
                  "literal_true_to_false": int(before["literal_pass"] and not after["literal_pass"]),
                  "gained_surface_matches": len(gained), "lost_surface_matches": len(lost),
                  "new_orthography_flags": int(not before["orthography_flag"] and after["orthography_flag"]),
                  "right_indirect_echo": int(form == "indirect" and after["echo"]),
                  "right_literal_pass_with_missing_surface_evidence": int(after["literal_pass"] and bool(after["missing_surface_evidence"]))}
        for group in ("overall", contract["language"], form):
            groups[group].update(counts)
    return {"diagnostic_only": True, "groups": {k: dict(v) for k, v in groups.items()}, "rows": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("contracts", "clause_contracts", "briefs", "left", "right"):
        p.add_argument(name)
    args = p.parse_args()
    try:
        report = compare(*(read_rows(getattr(args, name)) for name in
                           ("contracts", "clause_contracts", "briefs", "left", "right")))
    except (ValueError, OSError) as exc:
        p.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
