import unittest
import numpy as np
from tiltlab import simulate, estimate, metrics, SCENARIOS, METHODS, CAL, BASE_GAIN, DT

class TiltLabTests(unittest.TestCase):
    def test_reproducibility(self):
        a,b=simulate(123,"mixed"),simulate(123,"mixed")
        np.testing.assert_array_equal(a.accel,b.accel)
        np.testing.assert_array_equal(a.gyro,b.gyro)
    def test_no_nonfinite_estimates(self):
        for scenario in SCENARIOS:
            trial=simulate(100,scenario)
            estimates,gain=estimate(trial)
            for name in METHODS:
                self.assertTrue(np.isfinite(estimates[name]).all(),name)
            self.assertTrue(np.all((gain[CAL:]>=0)&(gain[CAL:]<=BASE_GAIN)))
    def test_dropout_predict_only(self):
        trial=simulate(100,"dropout")
        estimates,gain=estimate(trial)
        missing=np.flatnonzero(~np.isfinite(trial.accel[:,0]))
        self.assertTrue((gain[missing]==0).all())
        gyro_bias=trial.gyro[:CAL].mean()
        for m in ("Fixed gain","Adaptive gain"):
            np.testing.assert_allclose(estimates[m][missing]-estimates[m][missing-1],(trial.gyro[missing-1]-gyro_bias)*DT,atol=1e-10)
    def test_labels_not_used_by_estimator(self):
        trial=simulate(100,"mixed")
        original, _=estimate(trial)
        trial.truth[:]=999;trial.fault[:]=False
        again,_=estimate(trial)
        for name in METHODS: np.testing.assert_array_equal(original[name],again[name])
    def test_metrics(self):
        trial=simulate(100,"quiet")
        estimates,_=estimate(trial)
        results=metrics(trial,estimates)
        for name in METHODS:
            self.assertGreaterEqual(results[name]["rmse_deg"],0)
            self.assertIsNone(results[name]["fault_rmse_deg"])
    def test_no_future_lookahead(self):
        a=simulate(100,"mixed")
        original,_=estimate(a)
        a.accel[1200:]=0.3; a.gyro[1200:]=50
        changed,_=estimate(a)
        for name in METHODS: np.testing.assert_array_equal(original[name][:1200],changed[name][:1200])

if __name__=="__main__": unittest.main()
