"""Estimate token spend from CSV: model,input_tokens,output_tokens.

Rate JSON maps each model to input_per_million and output_per_million in a
single user-chosen currency. No rates are fetched; estimates exclude taxes,
tools and fees. Optional cached_input_tokens are a subset of input_tokens;
when nonzero, cached_input_per_million must be provided.
"""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from collections import defaultdict


def evaluate(rows, prices):
    def rate(value):
        result = Decimal(str(value))
        if not result.is_finite() or result < 0:
            raise ValueError("rate must be finite and nonnegative")
        return result

    model_usage = defaultdict(lambda: [0, 0, 0])
    for row in rows:
        model = row["model"]
        if not model or model not in prices:
            raise ValueError(f"missing price for model {model!r}")
        nums = [int(row[k]) for k in ("input_tokens", "output_tokens")]
        nums.append(int(row.get("cached_input_tokens", 0)))
        if min(nums) < 0 or nums[2]>nums[0]:
            raise ValueError("invalid token counts: cache must be a subset of input")
        for i, n in enumerate(nums):
            model_usage[model][i] += n
    if not model_usage:
        raise ValueError("empty usage records")
    result, total = {}, Decimal(0)
    for model, (inp, out, cached) in sorted(model_usage.items()):
        rates = prices[model]
        cached_rate = rate(rates["cached_input_per_million"]) if cached else Decimal(0)
        cost = (rate(rates["input_per_million"]) * (inp-cached) +
                cached_rate * cached + rate(rates["output_per_million"]) * out) / Decimal(1000000)
        total += cost
        result[model] = dict(input_tokens=inp, output_tokens=out, estimated_cost=str(cost),cached_input_tokens=cached)
    return dict(estimated_total=str(total), by_model=result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("rates_json")
    args = p.parse_args()
    try:
        with open(args.csv, encoding="utf-8", newline="") as f, open(args.rates_json, encoding="utf-8") as rates:
            result = evaluate(csv.DictReader(f), json.load(rates))
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
