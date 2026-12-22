import unittest
from jsonl_contract import verify


class ContractTest(unittest.TestCase):
    def test_bool_is_not_integer_and_invalid_json_is_separate(self):
        r = verify(['{"id":"a","count":2}','{"id":"b","count":true}', 'not json'],
                   {"id":"string","count":"integer"})
        self.assertEqual(r["invalid"], 2)
        self.assertEqual(r["errors"][0]["wrong_type"], ["count"])
        self.assertEqual(r["errors"][1]["problem"], "invalid JSON")

    def test_missing_extra_and_number(self):
        r = verify(['{"x":2.3,"private":"not shown"}','{}','{"x":1}'],
                   {"x":"number"}, True)
        self.assertEqual(r["invalid"], 2)
        self.assertEqual(r["errors"][0]["extra"], ["private"])
        self.assertNotIn("not shown", str(r))

    def test_nonstandard_nan(self):
        self.assertEqual(verify(['{"x":NaN}'],{"x":"number"})["invalid"],1)
