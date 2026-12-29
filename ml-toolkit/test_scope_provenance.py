import unittest
from scope_provenance import resolve


def observation(field, source, value):
    return dict(field=field, source=source, value=value)


class ScopeProvenanceTest(unittest.TestCase):
    def test_observed_and_confirmed_agree(self):
        rows = [observation("platform","observed","mobile"),
                observation("version","confirmed",2),
                observation("platform","text","mobile")]
        self.assertEqual(resolve(rows), dict(values={"platform":"mobile","version":2},
                                             conflicts=[],missing=[],ready=True))

    def test_unverified_hints_not_trusted(self):
        self.assertEqual(resolve([observation("version","text",2)])["missing"],
                         ["platform","version"])

    def test_conflicts_do_not_silently_prefer(self):
        rows = [observation("platform","observed","desktop"),
                observation("platform","text","mobile"),
                observation("version","confirmed",2),
                observation("version","observed",3)]
        self.assertEqual(resolve(rows)["conflicts"],["platform","version"])
        self.assertFalse(resolve(rows)["ready"])

    def test_contract(self):
        for row in [observation("version","text",True), observation("platform","guess","mobile"),
                    observation("version","observed",None)]:
            with self.assertRaises(ValueError): resolve([row])
