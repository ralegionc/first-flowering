"""
Sweep runner.

Produces three result files in results/:

  fig0_null_calibration.csv  -- constant effort, zero true shift. Every
                                estimator must come out at 0 days/decade here.
                                If this fails nothing downstream means anything.
  sweep_main.csv             -- effort growth x record density x true shift,
                                all estimators, bias / RMSE / CI coverage.
  lookup_table.csv           -- the practitioner artifact: given your effort
                                growth and record density, how many days/decade
                                of "advance" you get for free.

Runtime: ~15 min on a laptop. Set REPS lower to iterate.
"""

from __future__ import annotations

import itertools
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from phenology import (  # noqa: E402
    ESTIMATORS,
    analytic_min_bias_per_decade,
    rarefied_first,
    simulate_series,
    trend_per_decade,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")

# ---- design of the sweep --------------------------------------------------

N_YEARS = 30
SIGMA = 12.0          # within-population sd of onset dates (days)
DURATION = 14.0       # flowering window per individual (days)
YEAR_NOISE = 4.0      # interannual weather sd (days)
REPS = 400

GROWTH = [0.0, 0.05, 0.10, 0.20, 0.30, 0.40]      # continuous annual growth
N0 = [5, 10, 25, 50, 100, 250]                     # records in year 0
TRUE_SHIFT = [0.0, -0.2, -0.4]                     # days/year (0, -2, -4 /decade)


def run_cell(growth, n0, true_shift, reps=REPS, seed=0):
    """Simulate `reps` monitoring histories for one design cell."""
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(reps):
        years, obs, n_by_year, _ = simulate_series(
            rng,
            n_years=N_YEARS,
            n0=n0,
            growth=growth,
            true_shift_per_year=true_shift,
            sigma=SIGMA,
            duration=DURATION,
            year_noise=YEAR_NOISE,
        )
        rec = {}
        for name, fn in ESTIMATORS.items():
            idx = np.array([fn(x) for x in obs])
            slope, lo, hi = trend_per_decade(years, idx)
            rec[name] = (slope, lo, hi)
        idx_r = rarefied_first(rng, obs)
        rec["first_rarefied"] = trend_per_decade(years, idx_r)
        rows.append(rec)

    truth = true_shift * 10.0
    out = []
    for name in list(ESTIMATORS) + ["first_rarefied"]:
        slopes = np.array([r[name][0] for r in rows])
        los = np.array([r[name][1] for r in rows])
        his = np.array([r[name][2] for r in rows])
        out.append(
            dict(
                growth=growth,
                n0=n0,
                true_shift_per_decade=truth,
                estimator=name,
                mean_trend=float(slopes.mean()),
                # bias < 0 means spurious ADVANCE (earlier dates)
                bias=float(slopes.mean() - truth),
                sd_trend=float(slopes.std(ddof=1)),
                rmse=float(np.sqrt(np.mean((slopes - truth) ** 2))),
                coverage=float(np.mean((los <= truth) & (truth <= his))),
                p_sig_advance=float(np.mean(his < 0)),
            )
        )
    return out


def main():
    os.makedirs(RESULTS, exist_ok=True)

    # ---- Figure 0: null calibration -------------------------------------
    # Constant effort, no true shift. Any estimator that is not ~0 here is
    # broken, and we publish this before anything else.
    print("[fig0] null calibration (constant effort, zero true shift)")
    fig0 = []
    for n0 in N0:
        fig0 += run_cell(growth=0.0, n0=n0, true_shift=0.0, reps=REPS, seed=11 + n0)
    df0 = pd.DataFrame(fig0)
    df0.to_csv(os.path.join(RESULTS, "fig0_null_calibration.csv"), index=False)
    worst = df0.bias.abs().max()
    print(f"        max |bias| across all estimators/densities: {worst:.3f} days/decade")

    # ---- main sweep ------------------------------------------------------
    cells = list(itertools.product(GROWTH, N0, TRUE_SHIFT))
    print(f"[sweep] {len(cells)} cells x {REPS} reps")
    rows = []
    for i, (g, n0, ts) in enumerate(cells, 1):
        rows += run_cell(g, n0, ts, reps=REPS, seed=1000 + i)
        if i % 12 == 0:
            print(f"        {i}/{len(cells)}")
    df = pd.DataFrame(rows)
    df["analytic_bias"] = [
        analytic_min_bias_per_decade(r.n0, r.growth, SIGMA, N_YEARS, DURATION)
        if r.estimator == "first"
        else np.nan
        for r in df.itertuples()
    ]
    df.to_csv(os.path.join(RESULTS, "sweep_main.csv"), index=False)

    # ---- the lookup table ------------------------------------------------
    # What a practitioner needs: my effort grew at X%/yr and I have ~N
    # records/year at the start -- how much of my reported advance is free?
    lk = df[(df.true_shift_per_decade == 0.0) & (df.estimator == "first")].copy()
    lk["growth_pct_per_year"] = (np.exp(lk.growth) - 1) * 100
    lk["spurious_advance_days_per_decade"] = -lk.bias
    lk["pct_of_a_3d_per_decade_claim"] = 100 * lk.spurious_advance_days_per_decade / 3.0
    lk = lk[
        [
            "growth",
            "growth_pct_per_year",
            "n0",
            "spurious_advance_days_per_decade",
            "pct_of_a_3d_per_decade_claim",
            "p_sig_advance",
            "coverage",
            "analytic_bias",
        ]
    ].sort_values(["growth", "n0"])
    lk.to_csv(os.path.join(RESULTS, "lookup_table.csv"), index=False)

    print("\n[done] wrote results/fig0_null_calibration.csv, sweep_main.csv, lookup_table.csv")


if __name__ == "__main__":
    main()
