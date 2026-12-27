import json
from pathlib import Path
import tempfile
import unittest

from local_probe import load_prompts, Completion
from prompt_check import read_rows
from prompt_probe import parse, payload, run, DIALOGUE_EXAMPLES

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class PromptProbeTest(unittest.TestCase):
    def test_public_briefs_are_label_free_and_match_contract_ids(self):
        prompts = load_prompts(FIXTURES / "prompt-briefs.jsonl")
        self.assertEqual({key for key, _ in prompts},
                         set(read_rows(FIXTURES / "prompt-contracts.jsonl")))

    def test_payload_policy_changes_only_system_message(self):
        basic = payload("Бриф", "basic")
        retain = payload("Бриф", "retain")
        self.assertEqual(basic["messages"][1], {"role": "user", "content": "Бриф"})
        self.assertEqual(basic["messages"][1], retain["messages"][1])
        self.assertNotEqual(basic["messages"][0], retain["messages"][0])
        self.assertEqual({k: v for k, v in basic.items() if k != "messages"},
                         {k: v for k, v in retain.items() if k != "messages"})

    def test_dialogue_examples_preserve_target_and_decoding(self):
        direct = payload("Новый бриф", "direct")
        dialogue = payload("Новый бриф", "dialogue")
        self.assertEqual(dialogue["messages"][0], direct["messages"][0])
        self.assertEqual(dialogue["messages"][-1], direct["messages"][-1])
        self.assertEqual({k: v for k, v in dialogue.items() if k != "messages"},
                         {k: v for k, v in direct.items() if k != "messages"})
        for i, (example_input, example_output) in enumerate(DIALOGUE_EXAMPLES):
            user, assistant = dialogue["messages"][1 + i*2:3 + i*2]
            self.assertEqual(user, {"role": "user", "content": example_input})
            self.assertEqual(assistant["role"], "assistant")
            self.assertEqual(parse(assistant["content"]), example_output)
        with self.assertRaisesRegex(ValueError, "unknown policy"):
            payload("text", "typo")

    def test_rejects_invalid_output_without_empty_replacements(self):
        responses = iter(['{"prompt":"Күн: [күн]"}', '{"prompt":" "}'])
        seen = []

        def call(port, data):
            seen.append((port, data["messages"][1]["content"]))
            return next(responses)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "capture"
            self.assertEqual(run([("p01", "b1"), ("p02", "b2")],
                                 output, 8081, "basic", call=call), 2)
            self.assertEqual(read_rows(output / "outputs.jsonl"),
                             {"p01": {"id": "p01", "prompt": "Күн: [күн]"}})
            trace = read_rows(output / "trace.jsonl")
            self.assertIn("error", trace["p02"])
            self.assertEqual(trace["p02"]["response"], '{"prompt":" "}')
            self.assertEqual(seen, [(8081, "b1"), (8081, "b2")])
            with self.assertRaises(FileExistsError):
                run([("p03", "b3")], output, 8081, "basic", call=call)

    def test_rejects_extra_keys(self):
        with self.assertRaisesRegex(ValueError, "one prompt key"):
            parse(json.dumps({"prompt": "test", "id": "p01"}))

    def test_cap_is_explicit_and_only_payload_change(self):
        a,b=payload("text","direct"),payload("text","direct",384)
        self.assertEqual(a["max_tokens"],256)
        self.assertEqual(b["max_tokens"],384)
        self.assertEqual({k:v for k,v in a.items() if k!="max_tokens"},{k:v for k,v in b.items() if k!="max_tokens"})
        with self.assertRaises(ValueError):
            payload("text","direct",0)

    def test_length_and_stop_are_recorded_without_hiding_bad_json(self):
        replies=iter([Completion('{"prompt":"ok"}',"stop",{"completion_tokens":4}),
                      Completion('{"prompt":"unfinished',"length",{"completion_tokens":256})])
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"capture"
            self.assertEqual(run([("a","x"),("b","x")],out,8080,"direct",lambda *_:next(replies)),2)
            trace=read_rows(out/"trace.jsonl")
            self.assertEqual(trace["a"]["finish_reason"],"stop")
            self.assertEqual(trace["b"]["finish_reason"],"length")
            self.assertEqual(trace["b"]["usage"]["completion_tokens"],256)
            self.assertIn("error",trace["b"])


if __name__ == "__main__":
    unittest.main()
