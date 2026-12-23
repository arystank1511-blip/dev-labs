import unittest
from decimal import Decimal
from usage_budget import evaluate


class UsageTest(unittest.TestCase):
    def test_exact_cost_and_aggregation(self):
        prices = {"m": {"input_per_million":"0.25", "output_per_million":"1.5"}}
        rows = [dict(model="m",input_tokens="1000",output_tokens="100") for _ in range(2)]
        r = evaluate(rows, prices)
        self.assertEqual(Decimal(r["estimated_total"]), Decimal("0.0008"))
        self.assertEqual(r["by_model"]["m"]["input_tokens"], 2000)

    def test_missing_rate_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([dict(model="x", input_tokens="10", output_tokens="0")], {})

    def test_cached_tokens_not_double_counted(self):
        rows=[dict(model="m",input_tokens="1000000",output_tokens="1000000",cached_input_tokens="500000")]
        rates={"m":{"input_per_million":"2","output_per_million":"3","cached_input_per_million":".5"}}
        r=evaluate(rows,rates)
        self.assertEqual(Decimal(r["estimated_total"]),Decimal("4.25"))
        rows[0]["cached_input_tokens"]="2000000"
        with self.assertRaises(ValueError):
            evaluate(rows,rates)
