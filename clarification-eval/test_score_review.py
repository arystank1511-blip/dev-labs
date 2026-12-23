import unittest
from score_review import summarize, CRITERIA


def score(v):
    return dict.fromkeys(CRITERIA, v)


class ScoreReviewTest(unittest.TestCase):
    def test_decode_and_distinguish_ties(self):
        keys = {f"r{i}": dict(case_id=f"p{i}", language="ru" if i < 2 else "kk",
                            A="retain" if i % 2 else "direct", B="direct" if i % 2 else "retain")
                for i in range(4)}
        scores = {"r0": dict(A=score(1), B=score(1)), "r1": dict(A=score(0), B=score(0)),
                  "r2": dict(A=score(1), B=score(0)), "r3": dict(A=score(1), B=score(0))}
        r = summarize(keys, scores)
        self.assertEqual([r["overall"][k] for k in ("both_good", "both_bad", "direct_only", "retain_only")],
                         [1, 1, 1, 1])
        self.assertEqual(r["kk"]["direct"]["all_pass"], 1)

    def test_validation(self):
        keys = {"r": dict(case_id="p", language="ru", A="direct", B="retain")}
        with self.assertRaises(ValueError):
            summarize(keys, {})
        bad = score(1)
        bad["retention"] = True
        with self.assertRaises(ValueError):
            summarize(keys, {"r": dict(A=bad, B=score(0))})

    def test_duplicate_case_id_is_rejected(self):
        row = dict(case_id="p", language="ru", A="direct", B="retain")
        with self.assertRaises(ValueError):
            summarize({"a": row, "b": row}, {k: dict(A=score(1), B=score(1)) for k in "ab"})

    def test_new_arm_labels(self):
        row=dict(case_id="p",language="kk",A="direct",B="example")
        r=summarize({"a":row},{"a":dict(A=score(0),B=score(1))},("direct","example"))
        self.assertEqual(r["kk"]["example_only"],1)
        self.assertEqual(r["overall"]["example"]["all_pass"],1)
