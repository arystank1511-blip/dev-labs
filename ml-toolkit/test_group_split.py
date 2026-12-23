import unittest
from group_split import assign


class GroupSplitTest(unittest.TestCase):
    def test_whole_groups_and_reproducible(self):
        rows = [dict(id=str(i), group=str(i//2)) for i in range(12)]
        r = assign(rows, .3, 42)
        self.assertEqual(r, assign(reversed(rows), .3, 42))
        out = {x["id"]: x["split"] for x in r["assignments"]}
        self.assertTrue(all(out[str(i)] == out[str(i+1)] for i in range(0, 12, 2)))
        self.assertEqual(set(out.values()), {"train","test"})

    def test_one_large_group(self):
        r = assign([dict(id=str(i), group="big" if i<9 else "small") for i in range(10)], .01, 1)
        self.assertEqual(r["test_rows"], 1)
        with self.assertRaises(ValueError):
            assign([dict(id="x", group="only")], .2, 1)

    def test_exact_finds_reachable_target_and_never_splits_groups(self):
        rows=[dict(id=f"{g}:{i}",group=g) for g,n in (("a",6),("b",4),("c",4)) for i in range(n)]
        r=assign(rows,8/14,42,"exact")
        self.assertEqual(r["test_rows"],8)
        self.assertEqual({x["id"].split(":")[0] for x in r["assignments"] if x["split"]=="train"},{"a"})

    def test_exact_rejects_large_search(self):
        rows=[dict(id=str(i),group=str(i)) for i in range(1500)]
        with self.assertRaisesRegex(ValueError,"too large"):
            assign(rows,.2,42,"exact")
