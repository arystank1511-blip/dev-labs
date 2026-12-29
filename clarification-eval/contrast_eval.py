"""Evaluate whether a clarification policy reacts to changed user permission.

Each family contains one hard blocker and one allowed/delegated variant per
language. A policy succeeds on a contrast only if both complete slot sets
are right; detecting every blocker while over-asking on variants fails.
"""
import argparse
from collections import defaultdict
import json

from local_probe import VOCAB
from prompt_check import read_rows


def validate(gold):
    families = defaultdict(dict)
    for key, row in gold.items():
        family, lang, state = (row.get(k) for k in ("family", "language", "state"))
        if family not in VOCAB or lang not in ("ru", "kk") or state not in ("blocked", "allowed"):
            raise ValueError(f"{key}: invalid contrast metadata")
        expected = [family] if state == "blocked" else []
        if row.get("expected") != expected:
            raise ValueError(f"{key}: contrast requires exactly the annotated family slot or none")
        if (lang, state) in families[family]:
            raise ValueError(f"{family}: duplicate contrast cell")
        families[family][lang, state] = key
    if not families or any(len(cells) != 4 for cells in families.values()):
        raise ValueError("every family requires all four RU/KK blocked/allowed cells")
    return families


def evaluate(gold, predictions):
    families = validate(gold)
    if gold.keys() != predictions.keys():
        raise ValueError("prediction IDs must match all contrast cases exactly")
    observed = {}
    for key, row in predictions.items():
        slots = row.get("predicted")
        if (not isinstance(slots, list) or any(slot not in VOCAB for slot in slots)
                or len(set(slots)) != len(slots)):
            raise ValueError(f"{key}: invalid predicted slots")
        observed[key] = set(slots)
    groups = defaultdict(lambda: {"contrasts": 0, "both_exact": 0, "blocked_only_exact": 0,
                                  "allowed_only_exact": 0, "neither_exact": 0,
                                  "target_detected_when_blocked": 0,
                                  "target_requested_when_allowed": 0})
    rows = []
    family_pass = []
    for family, cells in sorted(families.items()):
        all_exact = True
        for lang in ("ru", "kk"):
            blocked, allowed = cells[lang, "blocked"], cells[lang, "allowed"]
            a, b = observed[blocked] == {family}, not observed[allowed]
            outcome = {(True,True):"both_exact",(True,False):"blocked_only_exact",
                       (False,True):"allowed_only_exact",(False,False):"neither_exact"}[a,b]
            all_exact &= a and b
            for name in ("overall", lang):
                g = groups[name]
                g["contrasts"] += 1
                g[outcome] += 1
                g["target_detected_when_blocked"] += int(family in observed[blocked])
                g["target_requested_when_allowed"] += int(family in observed[allowed])
            rows.append({"family":family,"language":lang,"blocked_id":blocked,"allowed_id":allowed,
                         "blocked_slots":sorted(observed[blocked]),"allowed_slots":sorted(observed[allowed]),
                         "outcome":outcome})
        if all_exact:
            family_pass.append(family)
    return {"groups":dict(groups),"fully_exact_families":family_pass,
            "families":len(families),"rows":rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gold")
    p.add_argument("predictions")
    args = p.parse_args()
    try:
        report = evaluate(read_rows(args.gold),read_rows(args.predictions))
    except (OSError, ValueError, TypeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    main()
