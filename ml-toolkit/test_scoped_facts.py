import unittest
from scoped_facts import resolve


class ScopedFactsTest(unittest.TestCase):
    def setUp(self):
        self.docs = [
            dict(id="old", family="exam", cycle=2026, facts={"open":"2025-12-22"}),
            dict(id="new", family="exam", cycle=2027, facts={"open":"2026-12-20","close_time":"18:00"}),
            dict(id="general", family="exam", cycle=None, facts={"payment_duration":"PT1H"}),
            dict(id="other", family="other", cycle=2026, facts={"open":"2025-12-01"}),
        ]

    def request(self, **kw):
        return dict(dict(id="q", family="exam", cycle=2026, field="open",
                         ranked=["new","other","old","general"]), **kw)

    def test_correct_cycle_even_when_ranked_lower(self):
        r = resolve(self.docs, [self.request()])[0]
        self.assertEqual(r["value"], "2025-12-22")
        self.assertEqual(r["evidence"], {"2025-12-22":["old"]})

    def test_wrong_cycle_is_not_contradiction(self):
        self.assertEqual(resolve(self.docs,[self.request(ranked=["new"])])[0]["decision"], "unknown")
        self.assertEqual(resolve(self.docs,[self.request(field="close_time")])[0]["decision"], "unknown")

    def test_missing_cycle_never_assumes_latest(self):
        for ranked in (["new"], ["new","old"], []):
            self.assertEqual(resolve(self.docs,[self.request(cycle=None,ranked=ranked)])[0]["decision"], "clarify_cycle")

    def test_general_duration_not_deadline(self):
        r=resolve(self.docs,[self.request(cycle=None,field="payment_duration",general=True)])[0]
        self.assertEqual(r["value"],"PT1H")
        self.assertEqual(resolve(self.docs,[self.request(cycle=None,field="open",general=True)])[0]["decision"],"unknown")

    def test_conflicting_values_and_duplicate_translation(self):
        copy=dict(self.docs[0],id="translation")
        conflict=dict(self.docs[0],id="conflict",facts={"open":"2025-12-21"})
        r=resolve(self.docs+[copy],[self.request(ranked=["old","translation"])])[0]
        self.assertEqual(r["decision"],"supported")
        self.assertEqual(len(r["evidence"]["2025-12-22"]),2)
        r=resolve(self.docs+[conflict],[self.request(ranked=["old","conflict"])])[0]
        self.assertEqual(r["decision"],"conflict")
        self.assertIsNone(r["value"])

    def test_invalid_contract(self):
        for req in [self.request(cycle=True), self.request(ranked=["old","old"]),
                    self.request(ranked=["missing"]), self.request(general=True)]:
            with self.assertRaises(ValueError): resolve(self.docs,[req])
