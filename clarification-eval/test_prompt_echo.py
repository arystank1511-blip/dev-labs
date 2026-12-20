import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prompt_check import check, normalized_rewrite, read_rows

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"


class PromptEchoTest(unittest.TestCase):
    def setUp(self):
        self.contracts = read_rows(FIXTURES / "prompt-contracts.jsonl")
        self.briefs = read_rows(FIXTURES / "prompt-briefs.jsonl")

    def test_fenced_copies_pass_literals_and_are_reported(self):
        copies = {
            key: {"prompt": "```text\r\n" + row["brief"].replace(" ", "\n  ") + "\r\n```"}
            for key, row in self.briefs.items()
        }
        report = check(self.contracts, copies, self.briefs)
        self.assertEqual(report["passed"], 4)
        self.assertEqual(report["echo"], {
            "count": 4, "total": 4, "ids": sorted(copies),
            "by_language": {"ru": {"echoes": 2, "total": 2},
                            "kk": {"echoes": 2, "total": 2}},
        })

    def test_non_echo_can_still_miss_intent(self):
        good = read_rows(FIXTURES / "prompt-good.jsonl")
        wrong = {
            key: {"prompt": ("Концертке шақыру жаз. " if row["language"] == "kk"
                             else "Напиши приглашение на концерт. ") + row["required"][0]}
            for key, row in self.contracts.items()
        }
        self.assertEqual(check(self.contracts, good, self.briefs),
                         check(self.contracts, wrong, self.briefs))
        self.assertEqual(check(self.contracts, good, self.briefs)["echo"]["count"], 0)

    def test_already_actionable_brief_is_not_an_error(self):
        output = read_rows(FIXTURES / "prompt-good.jsonl")
        briefs = {key: {"brief": row["prompt"]} for key, row in output.items()}
        report = check(self.contracts, output, briefs)
        self.assertEqual(report["passed"], 4)
        self.assertEqual(report["echo"]["count"], 4)

    def test_normalization_does_not_strip_multiple_blocks_or_change_punctuation(self):
        self.assertEqual(normalized_rewrite("~~~text\n  шай  и\u0306\n~~~"), "шай й")
        both = "```\nодин\n```\n```\nдва\n```"
        self.assertIn("```", normalized_rewrite(both))
        self.assertNotEqual(normalized_rewrite("Напиши!"), normalized_rewrite("напиши."))

    def test_cli_flag_and_invalid_brief_ids(self):
        def invoke(path):
            return subprocess.run(
                [sys.executable, str(ROOT / "prompt_check.py"),
                 str(FIXTURES / "prompt-contracts.jsonl"),
                 str(FIXTURES / "prompt-good.jsonl"), "--briefs", str(path)],
                capture_output=True, text=True, encoding="utf-8",
            )

        good = invoke(FIXTURES / "prompt-briefs.jsonl")
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(good.stdout)["echo"]["count"], 0)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "briefs.jsonl"
            path.write_text('{"id":"other","brief":"x"}\n', encoding="utf-8")
            invalid = invoke(path)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("missing briefs", invalid.stderr)
            self.assertIn("unexpected briefs", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
