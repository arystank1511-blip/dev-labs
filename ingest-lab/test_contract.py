import io
import unittest
from contract import read_csv,parse,FIELDS

def row(**kwargs):
    return dict(event_id="ev1",sku="sku1",effective_at="2027-01-01T00:00:00Z",delta="4",reason="receipt")|kwargs

class ContractTest(unittest.TestCase):
    def test_csv_exact_shape_and_integer(self):
        text=",".join(FIELDS)+"\nev1,sku1,2027-01-01T00:00:00Z,4,receipt\n"
        self.assertEqual(list(read_csv(io.StringIO(text)))[0].delta,4)
    def test_invalid_time_delta_sign(self):
        for bad in [row(effective_at="2027-02-30T00:00:00Z"),row(effective_at="2027-01-01T00:00:00+00:00"),row(delta="0"),row(delta="1.2"),row(delta="-4")]:
            with self.assertRaises(ValueError):parse(bad)
    def test_header_and_extra_values_rejected(self):
        for text in ["event_id,sku,delta\na,b,1",",".join(FIELDS)+"\na,b,2027-01-01T00:00:00Z,4,receipt,extra"]:
            with self.assertRaises(ValueError):list(read_csv(io.StringIO(text)))
