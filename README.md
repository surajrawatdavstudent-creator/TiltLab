# TiltLab

**Fault-aware tilt estimation with a low-cost inertial sensor model**

TiltLab studies a small but important question in embedded systems: how much should a device trust its accelerometer when estimating orientation while in motion? It compares four estimators against known simulated tilt.

This is a software experiment, not a tested physical IMU, and it is not a safety-critical orientation estimator.

## Why TiltLab exists

While working on a robotics prototype, I ran into a problem with my MPU-6050: the sensor was not working as expected. What initially felt like a hardware setback became a more interesting engineering question. How does a robot estimate its orientation when the data it receives cannot always be trusted?

TiltLab grew out of that question. Rather than depending on a functioning physical sensor, this project recreates several difficult measurement conditions in a controlled simulation and compares how different estimation methods respond. The goal is to understand not only when sensor fusion works, but also when it fails.

The initial simulator and benchmark were developed with AI assistance, based on this project motivation. The next step is to independently reproduce, extend, and eventually validate the experiment with a working IMU.

**[Read the full experimental report](results/TiltLab_Report.html)** · **[Explore the benchmark data](results/summary.csv)**

![Mean angular RMSE comparison across five simulated conditions](results/benchmark.png)

## Run locally

Python 3.10+ recommended. Create an optional virtual environment, then:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_experiment.py
```

The default benchmark evaluates 5 scenarios and 20 random seeds per scenario. To rerun with different seeds:

```sh
python run_experiment.py --seeds 20 --first-seed 500 --output results_repeat
```

Open `results/TiltLab_Report.html` in a browser. It works offline; charts are embedded. There are no external API calls.

## The model

- Sampling frequency: 100 Hz; 30 seconds per scenario.
- Motion: a smooth combination of two sinusoids preceded by stationary initialization.
- Accelerometer: projected gravity in two axes plus independent Gaussian noise (0.018 g standard deviation).
- Gyroscope: differentiated simulated angle with constant bias, gradual bias drift, and Gaussian noise (0.8°/s standard deviation).
- The first 1.5 seconds initialize tilt and estimate gyro bias. This period is excluded from metrics.
- Faults: simulated linear acceleration bursts, missing accelerometer readings, or an apparent rotation of gravity with nearly unchanged magnitude.

The last disturbance is deliberately challenging: an accelerometer can be wrong without its norm changing substantially.

## Estimators

1. **Accelerometer only:** angle = atan2(ax, az), converted to degrees. Retains the last valid angle during missing readings.
2. **Gyroscope only:** integrates bias-corrected angular velocity.
3. **Fixed gain:** predicts angle from gyro and corrects by a constant fraction of the accelerometer innovation.
4. **Adaptive gain:** uses the same prediction but scales the correction based on magnitude deviation and innovation size.

Notation (angles in degrees, acceleration in g):

```text
pred       = last_estimate + (gyro - estimated_bias) * dt
innovation = accel_angle - pred
k          = 1 - exp(-dt / 0.65)

c_norm     = exp(-((accel_norm - 1) / 0.13)^2)
c_angle    = exp(-(innovation / 12)^2)
k_adaptive = k * max(0.025, c_norm * c_angle)

estimate   = pred + k_adaptive * innovation
```

With missing accelerometer data, k_adaptive = 0. The coefficients are engineering heuristics, not optimized or estimated probabilities. The model is restricted to moderate single-axis tilts; it is not a full 3D orientation estimator.

## Results

Mean root-mean-square angle error in degrees, seeds 100–119:

| Scenario | Accelerometer | Gyroscope | Fixed gain | Adaptive gain |
|---|---:|---:|---:|---:|
| Clean | 1.03 | 2.14 | 0.17 | 0.17 |
| Linear acceleration | 7.79 | 2.14 | 6.45 | 0.86 |
| Dropout | 8.59 | 2.14 | 0.21 | 0.21 |
| Norm-preserving disturbance | 6.90 | 2.14 | 6.01 | 2.30 |
| Mixed | 13.57 | 2.14 | 9.12 | 2.52 |

The adaptive method reduces mean mixed-condition RMSE by about 72.4% relative to the fixed-gain estimator. It is not uniformly superior: its clean and dropout errors are marginally worse than fixed gain, and gyro-only estimation wins under mixed and norm-preserving scenarios. The simulated gyro's small residual bias and short time span favor integration.

These results use paired seeds across conditions and should not be interpreted as independent real-world trials. They are useful for illustrating filter trade-offs, not for claiming real device accuracy.

## Repository contents

- `tiltlab.py`: synthetic IMU model, four estimators, metrics.
- `run_experiment.py`: repeatable benchmark, CSV export, plots, standalone report.
- `tests/test_tiltlab.py`: six automated behavioral/regression checks.
- `results/trials.csv`: 400 method–scenario–seed results.
- `results/summary.csv`: aggregate RMSE, fault RMSE, peak error and standard deviation.
- `results/mixed_example.csv`: example time series with simulated truth and measurements.
- `results/benchmark.png`, `results/trace.png`: figures.
- `results/TiltLab_Report.html`: self-contained project report.
- `NEXT_STEPS.md`: suggested independent follow-up.

## Limitations

No physical hardware, calibration data, temperature variation, cross-axis rotations, real vibration spectrum, timing jitter, or long-duration validation. The thresholds were chosen heuristically; this is not a parameter-optimized or previously peer-reviewed algorithm. Ground truth is used exclusively for scoring. Reproduction, ablation, and physical experiments are the next appropriate steps.

## Background references

- Analog Devices, application note AN-1057, [Using an Accelerometer for Inclination Sensing](https://www.analog.com/en/resources/app-notes/an-1057.html).
- AHRS documentation, [Complementary Filter](https://ahrs.readthedocs.io/en/latest/filters/complementary.html).

The reference sources provide background; the simulation and comparison code are a separately implemented learning example.

## Contribution note

This initial implementation and report were produced with AI assistance. The results were generated by executing the included software, not by a physical experiment. For a portfolio or application, document independent modifications, replications, and explanations as your own work rather than describing this initial package as independently developed.
