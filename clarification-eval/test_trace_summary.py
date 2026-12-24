import unittest
from trace_summary import summarize


class TraceSummaryTest(unittest.TestCase):
    def test_request_error_and_length_separate_and_missing_usage(self):
        trace={"a":{"response":'{"prompt":"good"}',"finish_reason":"stop","usage":{"completion_tokens":4}},
               "b":{"response":"secret draft","finish_reason":"length","usage":{"completion_tokens":256},"error":"bad"},
               "c":{"error":"timeout"}}
        r=summarize(["a","b","c"],trace)
        self.assertEqual((r["valid"],r["attempted"]),(1,3))
        self.assertEqual(r["finish_reasons"],{"stop":1,"length":1,"unknown":1})
        self.assertEqual(r["failures"],{"response_error":1,"request_error":1})
        self.assertEqual(r["usage"]["completion_tokens"],dict(observed=2,missing=1,sum=260))
        self.assertIsNone(r["usage"]["prompt_tokens"]["sum"])
        self.assertNotIn("secret draft",str(r))

    def test_missing_row_and_false_valid(self):
        with self.assertRaises(ValueError):summarize(["x","y"],{"x":{"error":"timeout"}})
        with self.assertRaises(ValueError):summarize(["x"],{"x":{}})
