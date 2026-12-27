import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from point_in_time_audit import audit


def row(key,split,predict,feature,label):
    return dict(id=key,split=split,prediction_at=predict,features_available_at=feature,
                label_available_at=label)


TRAINED="2026-01-02T00:00:00Z"
BEFORE="2026-01-01T23:00:00Z"
AFTER="2026-01-02T01:00:00Z"


class TemporalAuditTests(unittest.TestCase):
    def test_timezone_boundary_and_test_label_delay(self):
        train=row("a","train",BEFORE,BEFORE,"2026-01-02T05:00:00+05:00")
        test=row("b","test",AFTER,TRAINED,"2026-01-03T00:00:00Z")
        self.assertTrue(audit([train,test],TRAINED)["healthy"])

    def test_distinct_leak_flags(self):
        train=row("a","train",AFTER,"2026-01-02T02:00:00Z",AFTER)
        test=row("b","test",TRAINED,AFTER,TRAINED)
        result=audit([test,train],TRAINED)
        self.assertEqual(result["failures"][0]["reasons"],["future_feature","train_prediction_after_freeze","train_label_after_freeze"])
        self.assertEqual(result["failures"][1]["reasons"],["future_feature","test_prediction_not_after_freeze"])
        self.assertEqual(result["invalid_rows"],2)

    def test_invalid_and_cli_gate(self):
        train=row("a","train",BEFORE,BEFORE,AFTER)
        test=row("b","test",AFTER,AFTER,AFTER)
        with self.assertRaises(ValueError):
            audit([train],TRAINED)
        with self.assertRaises(ValueError):
            audit([train,dict(test,prediction_at="2026-01-03T00:00:00")],TRAINED)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"events.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in [train,test]))
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("point_in_time_audit.py")),
                                   str(path),"--trained-at",TRAINED],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads(result.stdout)["failures"][0]["reasons"],["train_label_after_freeze"])
