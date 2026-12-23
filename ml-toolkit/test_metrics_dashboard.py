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

    def test_rate_and_missing_data(self):
        page=render({"Hit":{"numerator":3,"denominator":4},
                     "Empty":{"numerator":0,"denominator":0}})
        self.assertIn("75.0%",page)
        self.assertIn("3 / 4 cases",page)
        self.assertIn("Not measured",page)

    def test_invalid_rate_counts(self):
        for obj in ({"numerator":2,"denominator":1},{"numerator":True,"denominator":2},
                    {"numerator":0},{"numerator":-1,"denominator":1}):
            with self.subTest(obj=obj),self.assertRaises(ValueError):
                render({"rate":obj})
