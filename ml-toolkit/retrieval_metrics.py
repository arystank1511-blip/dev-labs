"""Evaluate retrieval from JSONL rows: id, gold (relevant IDs), ranked (unique IDs).

Run with --k 3. Hit, recall, reciprocal rank and binary nDCG are macro means.
Gold sets can contain many relevant IDs; a hit alone does not imply full coverage.
"""
import argparse
import json
import math


def evaluate(rows, k):
    if type(k) is not int or k < 1:
        raise ValueError("k must be positive")
    results, seen = [], set()
    for row in rows:
        key, gold, ranked = (row.get(x) for x in ("id", "gold", "ranked"))
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("unique nonempty query IDs required")
        for seq in (gold, ranked):
            if not isinstance(seq, list) or any(not isinstance(x, str) or not x for x in seq):
                raise ValueError(f"{key}: ID lists required")
            if len(seq) != len(set(seq)):
                raise ValueError(f"{key}: duplicate candidate or gold ID")
        if not gold:
            raise ValueError(f"{key}: gold set must not be empty")
        seen.add(key)
        gold = set(gold)
        ranks = [i for i, item in enumerate(ranked[:k], 1) if item in gold]
        dcg = sum(1 / math.log2(i + 1) for i in ranks)
        ideal = sum(1 / math.log2(i + 1) for i in range(1, min(k, len(gold)) + 1))
        results.append(dict(id=key, hit=int(bool(ranks)), recall=len(ranks) / len(gold),
                            reciprocal_rank=1 / ranks[0] if ranks else 0,
                            ndcg=dcg / ideal, missing=sorted(gold - set(ranked[:k]))))
    if not results:
        raise ValueError("no queries")
    metrics = ("hit", "recall", "reciprocal_rank", "ndcg")
    return {"k": k, "queries": len(results),
            "macro": {m: sum(r[m] for r in results) / len(results) for m in metrics},
            "details": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("--k", type=int, default=3)
    args = p.parse_args()
    try:
        with open(args.jsonl, encoding="utf-8") as f:
            result = evaluate((json.loads(s) for s in f if s.strip()), args.k)
    except (OSError, ValueError, AttributeError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
