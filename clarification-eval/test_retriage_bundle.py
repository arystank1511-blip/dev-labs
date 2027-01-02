import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from resume_brief import handoff
from retriage_pack import pack
from retriage_bundle import bundle

ROOT=Path(__file__).resolve().parent


class RetriageBundleTest(unittest.TestCase):
    def setUp(self):
        req={k:{"language":"ru","brief":"Маршрут"} for k in "ab"}
        self.h=handoff(req,{"a":{"predicted":["city"]},"b":{"predicted":["source"]}},
                       {"a":{"answers":{"city":{"kind":"value","value":"Астана"}}}})
        prompts,manifest=pack(self.h)
        self.prompts=[(r["id"],r["brief"]) for r in prompts]
        self.manifest={r["id"]:r for r in manifest}
        self.requests={r["id"]:{**r,"language":"ru"} for r in prompts}

    def test_packet_retains_missing_prediction_and_excluded(self):
        rows,report=bundle(self.h,self.prompts,self.manifest,self.requests,{})
        self.assertEqual(len(rows),1)
        self.assertIsNone(rows[0]["proposed"])
        self.assertEqual(report["counts"],{"review_missing_prediction":1,"excluded_waiting_for_answers":1})

    def test_stale_request_metadata_rejected(self):
        self.requests["a"]["language"]="kk"
        with self.assertRaisesRegex(ValueError,"metadata"):
            bundle(self.h,self.prompts,self.manifest,self.requests,{})

    def test_cli_generates_readable_unconfirmed_review_form(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"h").write_text(json.dumps(self.h))
            subprocess.run([sys.executable,str(ROOT/"retriage_pack.py"),str(p/"h"),str(p/"pack")],capture_output=True)
            (p/"pred").write_text(json.dumps({"id":"a","predicted":["city"]})+"\n")
            cmd=[sys.executable,str(ROOT/"retriage_bundle.py"),str(p/"h"),str(p/"pack"),str(p/"pred"),str(p/"out")]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            html=(p/"out/review.html").read_text()
            self.assertIn("Уже полученные ответы",html)
            self.assertIn('class="confirmed" type="checkbox"',html)
            self.assertNotIn('class="confirmed" type="checkbox" checked',html)
            report=json.loads((p/"out/report.json").read_text())
            self.assertEqual(report["rows"][0]["repeated_answered_slots"],["city"])
