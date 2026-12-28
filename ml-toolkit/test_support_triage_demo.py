import json
import tempfile
import unittest
from pathlib import Path
from support_triage_demo import run,render


class SupportDemoTest(unittest.TestCase):
    def test_report_reproduces_actual_rank_capture_and_controls(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"report"
            r=run(p)
            self.assertEqual([r[x]["raw"]["correct"] for x in ("word","char3","e5")],[13,12,15])
            self.assertEqual([r[x]["filtered"]["correct"] for x in ("word","char3","e5")],[16,16,16])
            self.assertEqual(r["e5"]["metadata_control"][0]["wrong_recommendations"],6)
            page=(p/"index.html").read_text()
            self.assertIn('data-method="e5"',page)
            self.assertIn("NoteDock is fictional",page)
            self.assertEqual(len(json.loads((p/"comparison.json").read_text())["controls"]),6)
            with self.assertRaises(FileExistsError):run(p)

    def test_untrusted_fixture_text_escaped(self):
        page=render({},[],[dict(id="x",state="active",version=2,platform="desktop",text="<img onerror=alert(1)>")],[])
        self.assertIn("&lt;img",page)
        self.assertNotIn("<img onerror",page)
