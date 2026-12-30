import unittest
from datetime import datetime,timedelta,timezone
from anomaly import score

def slots(values):
    start=datetime(2027,1,1,tzinfo=timezone.utc)
    return [dict(sensor="A",at=start+i*timedelta(minutes=10),state="missing" if v is None else "ok",value=v) for i,v in enumerate(values)]

class AnomalyTest(unittest.TestCase):
    def test_zero_mad_and_no_future_leak(self):
        r=score(slots([20,20,20,30,20]))
        self.assertEqual([x["score_state"] for x in r],["warmup"]*3+["scored"]*2)
        self.assertTrue(r[3]["anomaly"]);self.assertFalse(r[4]["anomaly"])
        self.assertEqual(r[4]["baseline"],20)
    def test_gap_restarts_warmup(self):
        r=score(slots([20,21,19,None,28]))
        self.assertEqual(r[-1]["score_state"],"warmup")
    def test_boundary_and_sensor_isolation(self):
        r=score(slots([20,20,20,22]))
        self.assertFalse(r[-1]["anomaly"])
        s=slots([25])[0];s["sensor"]="B"
        self.assertEqual(score(slots([20,20,20])+[s])[-1]["score_state"],"warmup")
    def test_invalid_params(self):
        with self.assertRaises(ValueError):score(slots([1]),min_history=5)
