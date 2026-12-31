import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from resume_brief import handoff
from retriage_pack import pack
from advance_round import advance

ROOT=Path(__file__).resolve().parent


class AdvanceRoundTest(unittest.TestCase):
    def setUp(self):
        original={"a":{"language":"ru","brief":"Маршрут."},"b":{"language":"kk","brief":"Жаз."}}
        self.before=handoff(original,{"a":{"predicted":["city"]},"b":{"predicted":["source"]}},
                            {"a":{"answers":{"city":{"kind":"value","value":"Астана"}}}})
        p,_=pack(self.before)
        r={"a":{"language":"ru","brief":p[0]["brief"]}}
        self.after=handoff(r,{"a":{"predicted":["city","budget"]}},
                           {"a":{"answers":{"city":{"kind":"value","value":"Алматы"},"budget":{"kind":"delegated"}}}})
        self.correction={"a":{"id":"a","slots":["city"],"reason":"Fictional user explicitly corrected city"}}

    def test_change_needs_correction_and_preserves_original(self):
        with self.assertRaisesRegex(ValueError,"explicit correction"):
            advance(self.before,self.after,{})
        result=advance(self.before,self.after,self.correction)
        next_row=result["next_handoff"]["rows"][0]
        self.assertEqual(next_row["original_brief"],"Маршрут.")
        self.assertEqual(next_row["user_responses"]["city"]["value"],"Алматы")
        self.assertEqual(result["history"][0]["previous_responses"]["city"]["value"],"Астана")
        self.assertEqual(result["history"][1]["state"],"excluded")

    def test_stale_second_round_rejected(self):
        self.after["rows"][0]["original_brief"]="unbound"
        with self.assertRaisesRegex(ValueError,"does not match"):
            advance(self.before,self.after,self.correction)

    def test_pending_second_round_not_exported(self):
        row=self.after["rows"][0]
        row["state"]="waiting_for_answers"
        row["missing_slots"]=["budget"]
        row["user_responses"].pop("budget")
        result=advance(self.before,self.after,{})
        self.assertIsNone(result["next_handoff"])
        self.assertEqual(result["history"][0]["current_responses"]["city"]["value"],"Алматы")

    def test_cli_creates_new_handoff_and_auditable_history(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"before").write_text(json.dumps(self.before))
            (p/"after").write_text(json.dumps(self.after))
            (p/"corrections").write_text(json.dumps(self.correction["a"])+"\n")
            cmd=[sys.executable,str(ROOT/"advance_round.py"),str(p/"before"),str(p/"after"),
                 "--corrections",str(p/"corrections"),"--output",str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            result=json.loads((p/"out/handoff.json").read_text())
            self.assertEqual(result["rows"][0]["original_brief"],"Маршрут.")
            self.assertTrue((p/"out/history.json").exists())
