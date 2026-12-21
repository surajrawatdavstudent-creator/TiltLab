# TiltLab

My MPU-6050 gave me trouble during a robotics project. I wanted to see how movement affects tilt readings, so I used a Python simulation to compare four methods. I used AI to help build the simulation and write the report.

In the mixed test, the adaptive filter had an average error of 2.52°, compared with 9.12° for the fixed filter. The gyroscope alone did better at 2.14°. These results still need a hardware test.

![Results across five tests](results/benchmark.png)

Run with Python 3.10 or later.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_experiment.py
```

[Report](results/TiltLab_Report.html) · [Data](results/summary.csv) · [Next steps](NEXT_STEPS.md)
