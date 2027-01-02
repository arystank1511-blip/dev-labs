import unittest
from calendar_slots import expected_slots
class CalendarSlotsTest(unittest.TestCase):
    def test_fixed_zone_and_weekday(self):
        r=expected_slots("2027-01-01","2027-01-03","Asia/Almaty",["08:00","09:00"],[4])
        self.assertEqual([s["slot_id"] for s in r["slots"]],["2027-01-01T03:00:00Z","2027-01-01T04:00:00Z"])
    def test_dst_gap_and_fold(self):
        r=expected_slots("2026-03-08","2026-03-08","America/New_York",["02:30"],[6])
        self.assertEqual(r["slots"],[]);self.assertEqual(r["nonexistent_local"],["2026-03-08T02:30"])
        r=expected_slots("2026-11-01","2026-11-01","America/New_York",["01:30"],[6])
        self.assertEqual(len(r["slots"]),2)
        self.assertNotEqual(r["slots"][0]["slot_id"],r["slots"][1]["slot_id"])
    def test_reject_duplicate_times_and_backwards_range(self):
        with self.assertRaises(ValueError):expected_slots("2027-01-02","2027-01-01","UTC",["08:00"],[4])
        with self.assertRaises(ValueError):expected_slots("2027-01-01","2027-01-01","UTC",["08:00"]*2,[4])
