import tempfile
import unittest
from pathlib import Path
from date_scope_demo import run, render
from bm25_search import read


class DateScopeDemoTest(unittest.TestCase):
    def test_offline_report_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"demo"
            r=run(out)
            self.assertEqual([v["hit1"] for v in r.values()],[4,2,4])
            self.assertEqual([v["resolved_correct"] for v in r.values()],[4,4,4])
            self.assertEqual([v["clarified"] for v in r.values()],[2,2,2])
            page=(out/"index.html").read_text()
            self.assertIn("data-method=\"char3\"",page)
            self.assertIn("https://www.gov.kz/",page)
            self.assertIn("not live registration advice",page)
            self.assertTrue((out/"comparison.json").is_file())
            with self.assertRaises(FileExistsError):run(out)

    def test_unsafe_source_links_rejected(self):
        with self.assertRaises(ValueError):
            render({},[],[dict(id="x",url="javascript:alert(1)",text="x")])
