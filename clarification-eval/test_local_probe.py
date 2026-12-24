import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from local_probe import BASE_POLICY, DECISION_RULE, load_prompts, run, extract_completion


class LocalProbeTests(unittest.TestCase):
    def test_only_brief_reaches_model_and_policy_is_only_payload_change(self):
        calls = []

        def fake(port, data):
            calls.append((port, data))
            return '{"slots": ["source", "source"]}'

        with tempfile.TemporaryDirectory() as root, redirect_stdout(io.StringIO()):
            for policy in ("original", "blockers-only"):
                out = Path(root) / policy
                self.assertEqual(run([("answer-revealing-id", "Please use my file.")], out,
                                     8080, policy, fake), 0)
                row = json.loads((out / "predictions.jsonl").read_text())
                self.assertEqual(row, {"id": "answer-revealing-id", "predicted": ["source"]})
        (port_a, a), (port_b, b) = calls
        self.assertEqual(port_a, port_b)
        self.assertEqual(a["messages"][0]["content"], BASE_POLICY)
        self.assertEqual(b["messages"][0]["content"], BASE_POLICY + DECISION_RULE)
        self.assertEqual(a["messages"][1], {"role": "user", "content": "Please use my file."})
        self.assertNotIn("answer-revealing-id", json.dumps(a))
        self.assertEqual({k: v for k, v in a.items() if k != "messages"},
                         {k: v for k, v in b.items() if k != "messages"})

    def test_bad_model_output_is_not_a_no_question_prediction(self):
        outputs = iter(['{"slots":[]}', '{"slots":["not-a-slot"]}', '<broken>'])
        with tempfile.TemporaryDirectory() as root, redirect_stdout(io.StringIO()):
            out = Path(root) / "output"
            prompts = [(str(i), "task") for i in range(3)]
            self.assertEqual(run(prompts, out, 8080, "original", lambda *_: next(outputs)), 2)
            self.assertEqual(json.loads((out / "predictions.jsonl").read_text()),
                             {"id": "0", "predicted": []})
            trace = [json.loads(x) for x in (out / "trace.jsonl").read_text().splitlines()]
            self.assertEqual(len(trace), 3)
            self.assertEqual(trace[-1]["response"], "<broken>")
            self.assertIn("error", trace[-1])

    def test_gold_labels_and_duplicate_ids_are_rejected_before_calls(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "data.jsonl"
            path.write_text('{"id":"a","brief":"task","expected":[]}\n')
            with self.assertRaisesRegex(ValueError, "label-free"):
                load_prompts(path)
            path.write_text('{"id":"a","brief":"task"}\n' * 2)
            with self.assertRaisesRegex(ValueError, "unique"):
                load_prompts(path)

    def test_finish_reason_and_usage_kept_even_on_invalid_content(self):
        body={"choices":[{"message":{"content":'{"slots":['},"finish_reason":"length"}],
              "usage":{"prompt_tokens":9,"completion_tokens":128,"total_tokens":137,"other":13}}
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            out=Path(d)/"capture"
            self.assertEqual(run([("a","brief")],out,8080,"original",
                                 lambda *_:extract_completion(body)),2)
            trace=json.loads((out/"trace.jsonl").read_text())
            self.assertEqual(trace["finish_reason"],"length")
            self.assertEqual(trace["usage"],{"prompt_tokens":9,"completion_tokens":128,"total_tokens":137})
            self.assertIn("error",trace)
            self.assertEqual((out/"predictions.jsonl").read_text(),"")

    def test_absent_usage_is_not_zero(self):
        body={"choices":[{"message":{"content":'{"slots":[]}'}}]}
        item=extract_completion(body)
        self.assertIsNone(item.finish_reason)
        self.assertIsNone(item.usage)
