"""One-axis attitude fusion experiment. All sensor readings are synthetic."""
from dataclasses import dataclass
import numpy as np

DT = 0.01
CAL = 150
DURATION = 30
SCENARIOS = ("quiet", "acceleration", "dropout", "norm_preserving", "mixed")
METHODS = ("Accelerometer", "Gyroscope", "Fixed gain", "Adaptive gain")
BASE_GAIN = 1 - np.exp(-DT / 0.65)

@dataclass
class Trial:
    t: np.ndarray
    truth: np.ndarray
    gyro: np.ndarray
    accel: np.ndarray
    fault: np.ndarray

def simulate(seed: int, scenario: str) -> Trial:
    """Generate a repeatable trajectory, gravity projection, and sensor faults.

    Accelerometer is in g; gyro is in degrees/second. Samples with unavailable
    accelerometer readings are NaN. Fault labels are available only for scoring.
    """
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    rng = np.random.default_rng(seed)
    t = np.arange(0, DURATION, DT)
    u = np.maximum(0, t - CAL * DT)
    ramp = 1 - np.exp(-u / 0.65)
    theta = ramp * (23 * np.sin(0.67*u) + 12 * np.sin(1.46*u + 0.4))
    rate = np.gradient(theta, DT)
    # Device sits still during calibration; a small slow bias remains afterward.
    bias = rng.normal(0.55, 0.2) + rng.normal(0.012, 0.004) * u
    gyro = rate + bias + rng.normal(0, 0.8, t.size)
    rad = np.deg2rad(theta)
    gravity = np.stack([np.sin(rad), np.cos(rad)], axis=1)
    acc = gravity + rng.normal(0, 0.018, gravity.shape)
    fault = np.zeros(t.size, dtype=bool)

    def event(start, end):
        q = (t >= start) & (t < end)
        fault[q] = True
        return q

    if scenario in ("acceleration", "mixed"):
        for start, end in [(5.5, 7.8), (13.2, 15.4), (23.5, 25.2)]:
            q = event(start, end)
            phase = (t[q] - start) / (end - start)
            pulse = np.sin(np.pi * phase)**0.65
            acc[q, 0] += rng.choice([-1, 1]) * rng.uniform(.35, .65) * pulse
            acc[q, 1] += rng.uniform(.15, .45) * pulse
    if scenario in ("dropout", "mixed"):
        for start, end in [(9, 11.2), (20.0, 21.7)]:
            acc[event(start, end)] = np.nan
    if scenario in ("norm_preserving", "mixed"):
        # A challenging apparent-gravity rotation: norm stays near 1 g.
        q = event(16.5, 19.4)
        apparent = rad[q] + np.deg2rad(rng.uniform(22, 38)) * np.sin(np.pi*(t[q]-16.5)/2.9)
        acc[q] = np.stack([np.sin(apparent), np.cos(apparent)], axis=1) + rng.normal(0,.018,(q.sum(),2))
    return Trial(t, theta, gyro, acc, fault)

def estimate(trial: Trial):
    """Causal estimates; 1.5 seconds of stationary calibration precedes scoring."""
    ax, az = trial.accel.T
    norm = np.hypot(ax, az)
    angle = np.rad2deg(np.arctan2(ax, az))
    bias = float(np.mean(trial.gyro[:CAL]))
    initial = float(np.median(angle[:CAL]))
    n = len(angle)
    out = {name: np.full(n, initial) for name in METHODS}
    gain = np.full(n, np.nan)

    for i in range(CAL, n):
        step = (trial.gyro[i-1] - bias) * DT
        available = np.isfinite(angle[i])
        out["Accelerometer"][i] = angle[i] if available else out["Accelerometer"][i-1]
        out["Gyroscope"][i] = out["Gyroscope"][i-1] + step
        fixed = out["Fixed gain"][i-1] + step
        adaptive = out["Adaptive gain"][i-1] + step
        if available:
            out["Fixed gain"][i] = fixed + BASE_GAIN * (angle[i] - fixed)
            # Use both magnitude anomaly and innovation. Neither uses truth labels.
            magnitude_score = np.exp(-((norm[i]-1.0)/0.13)**2)
            innovation_score = np.exp(-((angle[i]-adaptive)/12.0)**2)
            confidence = max(0.025, magnitude_score * innovation_score)
            gain[i] = BASE_GAIN * confidence
            out["Adaptive gain"][i] = adaptive + gain[i]*(angle[i]-adaptive)
        else:
            gain[i] = 0
            out["Fixed gain"][i] = fixed
            out["Adaptive gain"][i] = adaptive
    return out, gain

def metrics(trial, estimates):
    valid = np.arange(len(trial.t)) >= CAL
    results = {}
    for name, estimate in estimates.items():
        error = estimate - trial.truth
        fault = valid & trial.fault
        results[name] = {
            "rmse_deg": float(np.sqrt(np.mean(error[valid]**2))),
            "mae_deg": float(np.mean(np.abs(error[valid]))),
            "peak_deg": float(np.max(np.abs(error[valid]))),
            "fault_rmse_deg": float(np.sqrt(np.mean(error[fault]**2))) if fault.any() else None,
        }
    return results
