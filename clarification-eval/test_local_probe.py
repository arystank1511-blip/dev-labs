import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from local_probe import BASE_POLICY, DECISION_RULE, load_prompts, run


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
