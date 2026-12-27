"""Audit an exported chunk index against a current source manifest.

Sources JSONL: id, sha256, chunks (expected count at current chunking settings).
Index JSONL: id (unique chunk ID), doc_id, source_sha256. Report missing,
stale, surplus and orphan chunks without reading document text. Fingerprints
are supplied by the export; this verifies consistency, not content integrity.
Exit 1 for inconsistency, 2 for invalid input. Zero expected chunks is valid.
"""
import argparse
from collections import defaultdict
import json
import re

from bm25_search import read


def _id(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("nonempty string ID required")
    return value


def _hash(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("lowercase SHA-256 hex required")
    return value


def audit(sources, chunks):
    catalog = {}
    for row in sources:
        key = _id(row.get("id"))
        digest, count = _hash(row.get("sha256")), row.get("chunks")
        if key in catalog or type(count) is not int or count < 0:
            raise ValueError("unique source IDs and nonnegative integer chunk counts required")
        catalog[key] = (digest, count)
    current, stale = defaultdict(list), defaultdict(list)
    orphans, seen = [], set()
    for row in chunks:
        chunk, doc = _id(row.get("id")), _id(row.get("doc_id"))
        digest = _hash(row.get("source_sha256"))
        if chunk in seen:
            raise ValueError("duplicate chunk ID")
        seen.add(chunk)
        if doc not in catalog:
            orphans.append(chunk)
        elif digest != catalog[doc][0]:
            stale[doc].append(chunk)
        else:
            current[doc].append(chunk)
    details = []
    for doc, (_, expected) in sorted(catalog.items()):
        fresh = len(current[doc])
        details.append(dict(doc_id=doc, expected=expected, current=fresh,
                            missing=max(0, expected-fresh), surplus=max(0, fresh-expected),
                            stale=sorted(stale[doc])))
    totals = {key:sum(row[key] for row in details) for key in ("missing","surplus")}
    totals.update(stale=sum(len(row["stale"]) for row in details), orphan=len(orphans))
    return dict(healthy=not any(totals.values()), sources=len(catalog), indexed_chunks=len(seen),
                totals=totals, orphan_chunks=sorted(orphans), details=details)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources")
    p.add_argument("index")
    a = p.parse_args()
    try:
        result = audit(read(a.sources), read(a.index))
    except (OSError, ValueError, AttributeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, indent=2))
    return int(not result["healthy"])


if __name__ == "__main__":
    raise SystemExit(main())
