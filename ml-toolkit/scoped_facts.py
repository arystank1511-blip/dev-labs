"""Resolve manually structured facts within an explicit family/cycle/field.

Input evidence rows: id, family, cycle (integer or null for general facts),
facts (field -> value string). Input request rows: id, family, cycle, field,
ranked. General facts only answer explicitly general requests; a missing cycle
for a cycle-specific request always requires clarification. No NLP inference.
"""
import argparse
import json

from bm25_search import read


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("nonempty text label required")
    return value


def cycle(value):
    if value is not None and (type(value) is not int or not 1 <= value <= 9999):
        raise ValueError("cycle must be a year or null")
    return value


def resolve(evidence, requests):
    registry = {}
    for doc in evidence:
        key = label(doc.get("id"))
        family, year = label(doc.get("family")), cycle(doc.get("cycle"))
        facts = doc.get("facts")
        if key in registry or not isinstance(facts, dict):
            raise ValueError("unique document IDs and facts object required")
        for field, value in facts.items():
            label(field)
            label(value)
        registry[key] = (family, year, facts)
    if not registry:
        raise ValueError("empty evidence registry")
    results, seen = [], set()
    for req in requests:
        key, family, field = map(label, (req.get("id"), req.get("family"), req.get("field")))
        year = cycle(req.get("cycle"))
        general, ranked = req.get("general", False), req.get("ranked")
        if type(general) is not bool or (general and year is not None):
            raise ValueError("general request cannot specify a cycle")
        if key in seen or not isinstance(ranked, list) or any(
            not isinstance(doc, str) or doc not in registry for doc in ranked
        ) or len(set(ranked)) != len(ranked):
            raise ValueError("unique requests and known distinct ranked IDs required")
        seen.add(key)
        matches, excluded, candidate_cycles = {}, [], set()
        for doc in ranked:
            df, dy, facts = registry[doc]
            if df == family and dy is not None and field in facts:
                candidate_cycles.add(dy)
            if df != family or dy != year or field not in facts:
                excluded.append(doc)
            elif general or year is not None:
                matches.setdefault(facts[field], []).append(doc)
        state = ("clarify_cycle" if year is None and not general else
                 "conflict" if len(matches) > 1 else "supported" if matches else "unknown")
        results.append(dict(id=key, decision=state, value=next(iter(matches)) if state == "supported" else None,
                            evidence=matches, excluded=excluded, candidate_cycles=sorted(candidate_cycles)))
    if not results:
        raise ValueError("empty requests")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence")
    parser.add_argument("requests")
    args = parser.parse_args()
    try:
        rows = resolve(read(args.evidence), read(args.requests))
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        parser.exit(2, f"{exc}\n")
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
