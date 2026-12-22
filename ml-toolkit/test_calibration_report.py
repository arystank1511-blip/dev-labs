import unittest
from calibration_report import evaluate


class CalibrationTest(unittest.TestCase):
    def test_exact_and_overconfident(self):
        r = evaluate([dict(probability="0", label="0"), dict(probability="1", label="1")], 3)
        self.assertEqual((r["brier"], r["ece"]), (0, 0))
        self.assertIsNone(r["bins"][1]["observed_rate"])
        bad = evaluate([dict(probability="0.9", label="0")], 2)
        self.assertAlmostEqual(bad["brier"], .81)
        self.assertAlmostEqual(bad["ece"], .9)

    def test_range(self):
        with self.assertRaises(ValueError):
            evaluate([dict(probability="1.1", label="1")], 2)
