import unittest
from exam_scope_parser import parse


class ExamScopeParserTest(unittest.TestCase):
    def test_explicit_year_not_application_year(self):
        for text in ("Когда открылась регистрация на январское ЕНТ 2026 в 2025 году?",
                     "2026 жылғы қаңтар ҰБТ-сына тіркеу 2025 жылы қашан ашылды?"):
            self.assertEqual(parse(text)["cycle"],2026)

    def test_bare_calendar_year_and_ambiguous(self):
        for text in ("Когда открылась регистрация на январское ЕНТ в 2025 году?",
                     "Когда открылась регистрация на январское ЕНТ 2026 и январское ЕНТ 2027?",
                     "Қаңтар ҰБТ-сына тіркеу қашан ашылды?"):
            self.assertEqual(parse(text)["status"],"clarify_cycle")

    def test_general_and_close_fields(self):
        self.assertEqual(parse("До скольки регистрация на январское ЕНТ 2027?")["field"],"close_time")
        self.assertEqual(parse("Сколько времени на оплату январского ЕНТ?")["status"],"general_payment")
        self.assertEqual(parse("Январское ЕНТ: сколько времени на оплату?")["status"],"general_payment")
        self.assertEqual(parse("Январское ЕНТ: какая цена?")["status"],"unsupported_field")
        self.assertEqual(parse("Когда открылась библиотека?")["status"],"unsupported_domain")
