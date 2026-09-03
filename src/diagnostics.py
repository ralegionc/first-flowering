"""
Diagnostic: how often does the Cooke/Weibull onset estimator have to be rescued?

The estimator extrapolates below the observed minimum using the spacing of the
first three order statistics, so it can return values that are not physically
sensible. `est_weibull_onset` clamps those back to the observed minimum. An
estimator that needs rescuing often is not really an estimator, so the rate
belongs in the open, not buried in a try/except.

Writes results/weibull_clamp_rate.csv.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phenology import est_weibull_onset  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")

SIGMA, DURATION = 12.0, 14.0
NS = [5, 10, 25, 50, 100, 250, 1000, 5000]
REPS = 4000


def main():
    os.makedirs(RESULTS, exist_ok=True)
    rng = np.random.default_rng(4242)
    rows = []
    for n in NS:
        clamped = 0
        gaps = []
        for _ in range(REPS):
            x = rng.normal(0, SIGMA, n) + rng.uniform(0, DURATION, n)
            theta = est_weibull_onset(x)
            m = float(np.min(x))
            if np.isclose(theta, m):
                clamped += 1
            else:
                gaps.append(m - theta)
        rows.append(
            dict(
                n=n,
                clamp_rate=clamped / REPS,
                median_extrapolation_days=float(np.median(gaps)) if gaps else np.nan,
                p95_extrapolation_days=float(np.percentile(gaps, 95)) if gaps else np.nan,
            )
        )
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS, "weibull_clamp_rate.csv"), index=False)
    print(df.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print("\nwrote results/weibull_clamp_rate.csv")


if __name__ == "__main__":
    main()
