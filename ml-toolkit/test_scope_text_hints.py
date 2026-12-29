import unittest
from scope_text_hints import extract


class ScopeHintsTest(unittest.TestCase):
    def test_russian_and_kazakh(self):
        for text in ("На телефоне версия 2", "Телефонымда нұсқасы 2"):
            self.assertEqual(extract(text),[dict(field="platform",source="text",value="mobile"),
                                            dict(field="version",source="text",value=2)])

    def test_mixed_and_duplicate(self):
        self.assertEqual([r["value"] for r in extract("Desktop v2 и Android v3, v2")],
                         ["desktop","mobile",2,3])

    def test_no_version_from_numbers_or_decimal(self):
        self.assertEqual(extract("Ошибка 200, v2.5, 2027"), [])
        self.assertEqual(extract("mydesktop v2beta"), [])

    def test_negation_documented_limitation(self):
        self.assertEqual([r["value"] for r in extract("Не на телефоне, а на компьютере")],
                         ["desktop","mobile"])
