"""Find annotated surface evidence for individual constraints, not entailment.

Each case has named clauses with alternative exact token sequences.
Matching is NFC/casefolded, punctuation-separated; no stemming or translation.
The matched sequence is evidence to inspect, never a semantic score.
"""
import argparse
from collections import defaultdict
import json
import re
import unicodedata

from prompt_check import read_rows

WORD = re.compile(r"[^\W_]+", re.UNICODE)


def tokens(text):
    return WORD.findall(unicodedata.normalize("NFC", text).casefold())


def contains(haystack, needle):
    return any(haystack[i:i + len(needle)] == needle
               for i in range(len(haystack) - len(needle) + 1))


def inspect(contracts, outputs):
    if not contracts or contracts.keys() != outputs.keys():
        raise ValueError("contract and output IDs must match exactly")
    groups = defaultdict(lambda: {"cases": 0, "clauses": 0, "evidence_found": 0})
    rows = []
    for case_id, contract in contracts.items():
        language = contract.get("language")
        prompt = outputs[case_id].get("prompt")
        clauses = contract.get("clauses")
        if language not in ("ru", "kk") or not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"{case_id}: invalid language or prompt")
        if not isinstance(clauses, dict) or not clauses:
            raise ValueError(f"{case_id}: clauses must be a nonempty object")
        found, missing = {}, []
        words = tokens(prompt)
        for clause, alternatives in clauses.items():
            if (not isinstance(clause, str) or not clause.strip() or
                    not isinstance(alternatives, list) or not alternatives or
                    any(not isinstance(x, str) or not tokens(x) for x in alternatives)):
                raise ValueError(f"{case_id}: invalid clause alternatives")
            matches = [text for text in alternatives if contains(words, tokens(text))]
            if matches:
                found[clause] = matches
            else:
                missing.append(clause)
        rows.append({"id": case_id, "language": language, "matches": found,
                     "missing_surface_evidence": missing})
        for group in ("overall", language):
            groups[group]["cases"] += 1
            groups[group]["clauses"] += len(clauses)
            groups[group]["evidence_found"] += len(found)
    return {"diagnostic_only": True, "groups": dict(groups), "rows": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("contracts")
    p.add_argument("outputs")
    args = p.parse_args()
    try:
        report = inspect(read_rows(args.contracts), read_rows(args.outputs))
    except (ValueError, OSError) as exc:
        p.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
