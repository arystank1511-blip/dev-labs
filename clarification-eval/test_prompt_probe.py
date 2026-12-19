import json
from pathlib import Path
import tempfile
import unittest

from local_probe import load_prompts
from prompt_check import read_rows
from prompt_probe import parse, payload, run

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


if __name__ == "__main__":
    unittest.main()
