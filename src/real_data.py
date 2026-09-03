"""
Real-data arm: estimator spread on an actual record stream.

This half of the project makes NO causal claim. Effort and climate both trend
upward over the same decades, so in observational records they are collinear and
you cannot separate them -- which is precisely the error the simulation half is
about. What real data can show is the *spread*: how far apart the estimators land
when applied to the same records, and how that spread compares to the published
effect size.

Input: a CSV of flowering records with one row per observation. Required columns
(configurable): an observation date and nothing else. Optional: taxon, latitude,
longitude for stratification.

  python src/real_data.py --csv data/records.csv --date-col observed_on \
      --label my_species --min-records-per-year 5

Works directly on an iNaturalist CSV export (`observed_on`) or a GBIF
occurrence download (`eventDate`).
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from phenology import (  # noqa: E402
    ESTIMATORS,
    est_weibull_mle,
    rarefied_first,
    trend_per_decade,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")


def load_records(
    csv_path: str,
    date_col: str = "observed_on",
    doy_col: str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
) -> pd.DataFrame:
    """Load a record stream to a tidy frame with columns [year, doy]."""
    df = pd.read_csv(csv_path)
    if doy_col and doy_col in df.columns and "year" in df.columns:
        out = df[["year", doy_col]].rename(columns={doy_col: "doy"})
    else:
        if date_col not in df.columns:
            raise SystemExit(
                f"date column '{date_col}' not in {list(df.columns)[:12]}"
            )
        d = pd.to_datetime(df[date_col], errors="coerce", utc=True).dt.tz_localize(None)
        out = pd.DataFrame({"year": d.dt.year, "doy": d.dt.dayofyear})
    out = out.dropna().astype({"year": int, "doy": float})
    if year_min is not None:
        out = out[out.year >= year_min]
    if year_max is not None:
        out = out[out.year <= year_max]
    return out.reset_index(drop=True)


def annual_indices(df: pd.DataFrame, min_records: int = 5, seed: int = 0) -> pd.DataFrame:
    """Per-year value of every estimator, plus the year's record count."""
    rng = np.random.default_rng(seed)
    grouped = [
        (int(y), g.doy.to_numpy())
        for y, g in df.groupby("year")
        if len(g) >= min_records
    ]
    if len(grouped) < 8:
        raise SystemExit(
            f"only {len(grouped)} usable years after the min-records filter; "
            "a trend on this is not worth estimating"
        )
    years = np.array([y for y, _ in grouped])
    obs = [x for _, x in grouped]

    rows = {"year": years, "n_records": np.array([len(x) for x in obs])}
    for name, fn in ESTIMATORS.items():
        rows[name] = np.array([fn(x) for x in obs])
    rows["weibull_mle"] = np.array([est_weibull_mle(x) for x in obs])
    rows["first_rarefied"] = rarefied_first(rng, obs)
    return pd.DataFrame(rows)


def estimator_spread(idx: pd.DataFrame) -> pd.DataFrame:
    """Trend (days/decade) per estimator on the same records."""
    years = idx.year.to_numpy().astype(float)
    out = []
    for name in idx.columns:
        if name in ("year", "n_records"):
            continue
        slope, lo, hi = trend_per_decade(years, idx[name].to_numpy())
        out.append(
            dict(
                estimator=name,
                trend_days_per_decade=slope,
                ci_low=lo,
                ci_high=hi,
                significant=bool(hi < 0 or lo > 0),
            )
        )
    return pd.DataFrame(out).sort_values("trend_days_per_decade")


def effort_growth(idx: pd.DataFrame) -> float:
    """Continuous annual growth rate of records/year, by log-linear fit.

    This is the number you carry into the simulation lookup table.
    """
    from scipy import stats

    res = stats.linregress(idx.year.to_numpy().astype(float), np.log(idx.n_records.to_numpy()))
    return float(res.slope)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--date-col", default="observed_on")
    ap.add_argument("--doy-col", default=None)
    ap.add_argument("--label", default="real")
    ap.add_argument("--year-min", type=int, default=None)
    ap.add_argument("--year-max", type=int, default=None)
    ap.add_argument("--min-records-per-year", type=int, default=5)
    a = ap.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    df = load_records(a.csv, a.date_col, a.doy_col, a.year_min, a.year_max)
    idx = annual_indices(df, min_records=a.min_records_per_year)
    spread = estimator_spread(idx)
    g = effort_growth(idx)

    idx.to_csv(os.path.join(RESULTS, f"{a.label}_annual_index.csv"), index=False)
    spread.to_csv(os.path.join(RESULTS, f"{a.label}_estimator_spread.csv"), index=False)

    first = float(spread.loc[spread.estimator == "first", "trend_days_per_decade"].iloc[0])
    mean_ = float(spread.loc[spread.estimator == "mean", "trend_days_per_decade"].iloc[0])
    print(f"records            : {len(df):,} across {len(idx)} usable years")
    print(f"effort growth      : {g:+.3f}/yr  ({(np.exp(g)-1)*100:+.1f}%/yr)")
    print(f"first-date trend   : {first:+.2f} days/decade")
    print(f"mean-date trend    : {mean_:+.2f} days/decade")
    print(f"spread across all  : {spread.trend_days_per_decade.max() - spread.trend_days_per_decade.min():.2f} days/decade")
    print(f"\nwrote results/{a.label}_annual_index.csv and {a.label}_estimator_spread.csv")


if __name__ == "__main__":
    main()
