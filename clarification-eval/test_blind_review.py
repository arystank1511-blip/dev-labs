from collections import Counter
from pathlib import Path
import unittest

from blind_review import build
from prompt_check import read_rows
from prompt_probe import DIRECT, EXAMPLES, payload

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class BlindReviewTest(unittest.TestCase):
    def setUp(self):
        self.briefs = read_rows(FIXTURES / "review-briefs.jsonl")
        self.contracts = read_rows(FIXTURES / "review-contracts.jsonl")
        self.retain = {key: {"prompt": "copy " + row["brief"]} for key, row in self.briefs.items()}
        self.direct = {key: {"prompt": "Синтетический контроль"} for key in self.briefs}

    def test_balance_mapping_and_no_metadata_leak(self):
        args = self.contracts, self.briefs, self.retain, self.direct, 42
        sheet, key = build(*args)
        self.assertEqual((sheet, key), build(*args))
        self.assertEqual(len(sheet), 8)
        self.assertEqual(Counter((r["language"], r["form"], r["A"]) for r in key),
                         Counter({(lang, form, arm): 1 for lang in ("ru", "kk")
                                  for form in ("direct", "indirect")
                                  for arm in ("retain", "direct")}))
        self.assertEqual(Counter((row["language"], row["A"]) for row in key),
                         Counter({(lang, arm): 2 for lang in ("ru", "kk")
                                  for arm in ("retain", "direct")}))
        for a, b in zip(sheet, key):
            self.assertEqual(set(a), {"id", "brief", "A", "B"})
            self.assertEqual(a["id"], b["id"])
            for label in ("A", "B"):
                self.assertEqual(a[label], getattr(self, b[label])[b["case_id"]]["prompt"])

    def test_missing_form_in_stratified_review_is_rejected(self):
        self.contracts[next(iter(self.contracts))].pop("form")
        with self.assertRaisesRegex(ValueError, "every form"):
            build(self.contracts, self.briefs, self.retain, self.direct, 42)

    def test_incomplete_capture_is_rejected(self):
        self.direct.pop(next(iter(self.direct)))
        with self.assertRaisesRegex(ValueError, "missing outputs"):
            build(self.contracts, self.briefs, self.retain, self.direct, 42)

    def test_only_new_instruction_changes(self):
        retain, direct = payload("Тест", "retain"), payload("Тест", "direct")
        retain["messages"][0]["content"] += DIRECT
        self.assertEqual(retain, direct)

    def test_named_arms_and_example_only_clause(self):
        direct,example=payload("Тест","direct"),payload("Тест","example")
        direct["messages"][0]["content"]+=EXAMPLES
        self.assertEqual(direct,example)
        sheet,key=build(self.contracts,self.briefs,self.retain,self.direct,42,("direct","example"))
        self.assertTrue(all({r["A"],r["B"]}=={"direct","example"} for r in key))
        self.assertTrue(all(set(r)=={"id","brief","A","B"} for r in sheet))
        with self.assertRaises(ValueError):
            build(self.contracts,self.briefs,self.retain,self.direct,42,("pairs","example"))


if __name__ == "__main__":
    unittest.main()
