"""Flag orthographic outliers in RU/KK outputs without claiming language identification."""
import argparse
from collections import defaultdict
import json
import re
import unicodedata

from prompt_check import read_rows

WORDS = re.compile(r"[^\W_]+", re.UNICODE)
KK_SPECIFIC = frozenset("әғқңөұүһі")


def script(character):
    name = unicodedata.name(character, "")
    return "latin" if name.startswith("LATIN ") else "cyrillic" if name.startswith("CYRILLIC ") else "other"


def inspect(contracts, briefs, outputs):
    if not contracts or contracts.keys() != outputs.keys() or contracts.keys() != briefs.keys():
        raise ValueError("contract, brief and output IDs must match exactly")
    groups = defaultdict(lambda: {"cases": 0, "flagged_cases": 0})
    rows = []
    for key, contract in contracts.items():
        lang = contract.get("language")
        brief, prompt = briefs[key].get("brief"), outputs[key].get("prompt")
        if lang not in ("ru", "kk") or any(not isinstance(x, str) or not x.strip() for x in (brief, prompt)):
            raise ValueError(f"{key}: invalid language or text")
        # Ignore tokens already in the brief, e.g. URL or required names.
        known = set(WORDS.findall(unicodedata.normalize("NFC", brief).casefold()))
        novel = sorted(set(WORDS.findall(unicodedata.normalize("NFC", prompt).casefold())) - known)
        kk_marks = [w for w in novel if set(w) & KK_SPECIFIC] if lang == "ru" else []
        mixed = [w for w in novel if {"latin", "cyrillic"} <= {script(ch) for ch in w}]
        # Distinctive letters are only a one-direction signal. In KK, Russian-looking
        # loanwords cannot be distinguished reliably, so don't classify them.
        flagged = bool(kk_marks or mixed)
        rows.append({"id": key, "language": lang, "novel_kk_marked_tokens_in_ru": kk_marks,
                     "novel_latin_cyrillic_mixed_tokens": mixed, "flagged": flagged})
        for group in ("overall", lang):
            groups[group]["cases"] += 1
            groups[group]["flagged_cases"] += int(flagged)
    return {"diagnostic_only": True, "groups": dict(groups), "rows": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("contracts")
    p.add_argument("briefs")
    p.add_argument("outputs")
    args = p.parse_args()
    try:
        report = inspect(*(read_rows(getattr(args, arg)) for arg in ("contracts", "briefs", "outputs")))
    except (OSError, ValueError) as exc:
        p.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
