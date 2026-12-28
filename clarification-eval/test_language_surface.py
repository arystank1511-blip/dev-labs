import json
from pathlib import Path
import subprocess
import sys
import unittest

from language_surface import inspect

ROOT = Path(__file__).resolve().parent


class LanguageSurfaceTest(unittest.TestCase):
    def test_known_latin_name_or_kk_is_not_new_flag(self):
        c = {"a": {"language": "ru"}}
        b = {"a": {"brief": "Укажи URL и Қайрат."}}
        o = {"a": {"prompt": "Сохрани URL и Қайрат."}}
        self.assertFalse(inspect(c, b, o)["rows"][0]["flagged"])

    def test_novel_kk_letters_and_mixed_scripts(self):
        c = {"a": {"language": "ru"}}
        b = {"a": {"brief": "Напиши о URL."}}
        o = {"a": {"prompt": "URL, сақта и UРL."}}
        r = inspect(c, b, o)["rows"][0]
        self.assertEqual(r["novel_kk_marked_tokens_in_ru"], ["сақта"])
        self.assertEqual(r["novel_latin_cyrillic_mixed_tokens"], ["uрl"])

    def test_kk_absence_of_markers_not_failure(self):
        c = {"a": {"language": "kk"}}
        b = {"a": {"brief": "Жаз."}}
        o = {"a": {"prompt": "Математика."}}
        self.assertFalse(inspect(c,b,o)["rows"][0]["flagged"])

    def test_actual_replay_cli_flags_r02_indirect_only(self):
        result = subprocess.run([sys.executable, str(ROOT/"language_surface.py"),
                    str(ROOT/"fixtures/review-contracts.jsonl"),
                    str(ROOT/"fixtures/review-briefs.jsonl"),
                    str(ROOT/"results/qwen-dialogue-2026-12-27/dialogue/outputs.jsonl")],
                    text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        r = json.loads(result.stdout)
        self.assertEqual([row["id"] for row in r["rows"] if row["flagged"]], ["r02-indirect"])
