import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from resume_brief import handoff
from retriage_pack import pack
from local_probe import load_prompts

ROOT=Path(__file__).resolve().parent


class RetriagePackTest(unittest.TestCase):
    def setUp(self):
        req={k:{"language":"ru","brief":"Исходный текст."} for k in "abc"}
        pred={"a":{"predicted":["city","recipient"]},"b":{"predicted":["budget"]}}
        answers={"a":{"answers":{"city":{"kind":"value","value":"Астана"},
                                 "recipient":{"kind":"placeholder","value":"[имя]"}}}}
        self.handoff=handoff(req,pred,answers)

    def test_exports_only_ready_with_literal_answers(self):
        prompts,manifest=pack(self.handoff)
        self.assertEqual([row["id"] for row in prompts],["a"])
        self.assertEqual(set(prompts[0]),{"id","brief"})
        body=json.loads(prompts[0]["brief"])
        self.assertEqual(body["original_request"],"Исходный текст.")
        self.assertEqual(body["explicit_user_responses"]["recipient"],{"kind":"placeholder","value":"[имя]"})
        self.assertEqual([row["state"] for row in manifest],
              ["ready_for_retriage","waiting_for_answers","review_missing_prediction"])
        self.assertIsNone(manifest[2]["prompt_sha256"])

    def test_tampered_state_or_response_rejected(self):
        self.handoff["rows"][1]["state"]="ready_for_retriage"
        with self.assertRaisesRegex(ValueError,"inconsistent"):
            pack(self.handoff)
        self.handoff["rows"][1]["state"]="waiting_for_answers"
        self.handoff["rows"][0]["user_responses"]["city"]={"kind":"value"}
        with self.assertRaisesRegex(ValueError,"invalid response"):
            pack(self.handoff)

    def test_cli_partial_pack_loads_in_local_probe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"handoff").write_text(json.dumps(self.handoff))
            cmd=[sys.executable,str(ROOT/"retriage_pack.py"),str(p/"handoff"),str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual([key for key,_ in load_prompts(p/"out/prompts.jsonl")],["a"])
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
