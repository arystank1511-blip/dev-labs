import pathlib
import tempfile
import unittest
from record_contract import validate,read

BASE=dict(sensor="x",event_at="2027-01-01T10:00:00+05:00",received_at="2027-01-01T05:02:00Z",value=20,unit="C",status="ok")

class ContractTest(unittest.TestCase):
    def test_utc_and_zero(self):
        r=validate(dict(BASE,value=0))
        self.assertEqual(r["event"].hour,5);self.assertEqual(r["value"],0)
    def test_fault_no_measurement(self):
        self.assertIsNone(validate(dict(BASE,status="fault",value=None))["value"])
    def test_reject_invalid(self):
        for data in (dict(value=True),dict(value=float("nan")),dict(unit="F"),dict(received_at="2027-01-01T04:00Z"),dict(status="fault"),dict(event_at="2027-01-01T05:00")):
            with self.subTest(data=data),self.assertRaises(ValueError):validate(dict(BASE,**data))
    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"bad.jsonl";p.write_text('{"sensor":"x","sensor":"y"}')
            with self.assertRaisesRegex(ValueError,"duplicate JSON key"):read(p)
