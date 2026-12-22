from html.parser import HTMLParser
import unittest
from metrics_dashboard import render


class DashboardTest(unittest.TestCase):
    def test_escaped_names_and_semantic_values(self):
        page=render({"<script>alert(1)</script>":.75,"Requests":150})
        self.assertNotIn("<script>",page)
        self.assertIn("&lt;script&gt;",page)
        self.assertIn("<dd>0.75</dd>",page)
        self.assertIn("viewport",page)
        HTMLParser().feed(page)

    def test_reject_invalid_numeric_values(self):
        for value in (-1,float("nan"),True,"12"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                render({"metric":value})
