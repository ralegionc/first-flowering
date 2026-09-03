"""
Generative model of flowering observations under growing observer effort,
plus the annual date-index estimators used in the phenology literature.

The whole project rests on one asymmetry:

    - The MINIMUM of a sample depends on the sample size.
    - Quantiles and the mean of a sample do not (in expectation, for large n).

So an index built on first-observation dates advances as effort grows even when
the underlying biology is perfectly static. Everything else here is bookkeeping
around measuring how big that artifact is.

Author's note on scope: this module makes no claim about real phenology. It is a
data-generating process with known truth, used to characterise estimators.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

# --------------------------------------------------------------------------
# Generative model
# --------------------------------------------------------------------------


def effort_by_year(n_years: int, n0: float, growth: float, cap: int = 5000) -> np.ndarray:
    """Records available per year under exponential effort growth.

    Parameters
    ----------
    n0      : records in year 0
    growth  : continuous annual growth rate (0.35 ~= +42%/yr)
    cap     : hard ceiling on records/year.

    The cap is deliberately conservative: capping effort *reduces* the measured
    artifact, so any bias we report is a lower bound for uncapped programmes.
    """
    t = np.arange(n_years)
    n = n0 * np.exp(growth * t)
    return np.clip(np.round(n), 1, cap).astype(int)


def simulate_year(
    rng: np.random.Generator,
    n_records: int,
    mu: float,
    sigma: float,
    duration: float,
) -> np.ndarray:
    """Observed flowering-record dates for one year.

    Each record is a randomly encountered individual: its onset is
    Normal(mu, sigma), and it is encountered at a uniformly random point within
    its `duration`-day flowering window. So the observed-date distribution is
    Normal(mu, sigma) convolved with Uniform(0, duration) -- unimodal, mildly
    right-shifted, and (crucially) with the same shape every year unless the
    biology changes.
    """
    onset = rng.normal(mu, sigma, size=n_records)
    lag = rng.uniform(0.0, duration, size=n_records)
    return onset + lag


def simulate_series(
    rng: np.random.Generator,
    n_years: int = 30,
    n0: float = 25,
    growth: float = 0.15,
    mu0: float = 120.0,
    true_shift_per_year: float = 0.0,
    sigma: float = 12.0,
    duration: float = 14.0,
    year_noise: float = 4.0,
    cap: int = 5000,
):
    """One synthetic monitoring history.

    Returns (years, list_of_observed_date_arrays, n_by_year, true_mu_by_year).

    `year_noise` is interannual weather: a random shift shared by all plants in
    a year. It does not bias any estimator but it is the dominant source of
    trend uncertainty, so leaving it out would make every method look far more
    precise than it is in the field.
    """
    years = np.arange(n_years)
    n_by_year = effort_by_year(n_years, n0, growth, cap=cap)
    mu_by_year = mu0 + true_shift_per_year * years + rng.normal(0, year_noise, n_years)
    obs = [
        simulate_year(rng, int(n), float(mu), sigma, duration)
        for n, mu in zip(n_by_year, mu_by_year)
    ]
    return years, obs, n_by_year, mu_by_year


# --------------------------------------------------------------------------
# Annual index estimators
# --------------------------------------------------------------------------


def est_first(x: np.ndarray) -> float:
    """First-observation date. The estimator this project is about."""
    return float(np.min(x))


def est_q05(x: np.ndarray) -> float:
    return float(np.percentile(x, 5))


def est_q10(x: np.ndarray) -> float:
    return float(np.percentile(x, 10))


def est_mean(x: np.ndarray) -> float:
    return float(np.mean(x))


def est_norm_p05(x: np.ndarray) -> float:
    """Model-based 5th percentile: fit a Normal by MLE, report mu - 1.645*sd.

    Effort-invariant by construction -- it estimates a property of the
    population distribution rather than of the sample. This is the cheap fix.
    """
    if x.size < 3:
        return float(np.min(x))
    mu, sd = float(np.mean(x)), float(np.std(x, ddof=1))
    return mu + stats.norm.ppf(0.05) * sd


def est_weibull_onset(x: np.ndarray) -> float:
    """Cooke's (1979) order-statistic estimator of the lower bound of support.

    This is the cheap, closed-form version of the 'Weibull-corrected first
    date' used widely in the phenology literature: it extrapolates below the
    observed minimum using the spacing of the first three order statistics.

        theta = x1 - (x2 - x1)^2 / ((x3 - x2) - (x2 - x1))

    It is the most ambitious estimator here -- it targets the true onset rather
    than an arbitrary quantile -- and correspondingly the least stable, because
    it is a function of three data points. We clamp it to a physically sensible
    window rather than letting it run away. The clamping rate is measured and
    published (src/diagnostics.py -> results/weibull_clamp_rate.csv): it is
    60-68% at every sample size, i.e. two runs in three this "correction" just
    returns the observed minimum. An estimator that needs rescuing that often
    is not a solution, which is why that number is in the open.
    """
    if x.size < 5:
        return float(np.min(x))
    x1, x2, x3 = np.sort(x)[:3]
    d1, d2 = x2 - x1, x3 - x2
    denom = d2 - d1
    if denom <= 1e-9:
        return float(x1)
    theta = x1 - (d1 * d1) / denom
    lo = float(x1) - 6.0 * float(np.std(x))
    if not np.isfinite(theta) or theta < lo or theta > x1:
        return float(x1)
    return float(theta)


def est_weibull_mle(x: np.ndarray) -> float:
    """3-parameter Weibull location by MLE. Slower; used on real data only."""
    if x.size < 10:
        return float(np.min(x))
    try:
        _shape, loc, _scale = stats.weibull_min.fit(x)
        if not np.isfinite(loc) or loc > np.min(x) or loc < np.min(x) - 10 * np.std(x):
            return float(np.min(x))
        return float(loc)
    except Exception:
        return float(np.min(x))


ESTIMATORS = {
    "first": est_first,
    "q05": est_q05,
    "q10": est_q10,
    "mean": est_mean,
    "norm_p05": est_norm_p05,
    "weibull_onset": est_weibull_onset,
}

# Human-readable names, used in figures and tables.
LABELS = {
    "first": "First observation (min)",
    "q05": "5th percentile",
    "q10": "10th percentile",
    "mean": "Mean date",
    "norm_p05": "Model-based 5th pct",
    "weibull_onset": "Weibull onset",
    "first_rarefied": "First obs, effort-rarefied",
    "weibull_mle": "Weibull onset (MLE)",
}


def rarefied_first(rng: np.random.Generator, obs: list[np.ndarray], n_target: int | None = None):
    """First-observation index after subsampling every year to a common n.

    The no-refit fix: if you must use first dates, hold effort constant by
    throwing data away. Unbiased, but the variance cost is set by the *worst*
    year in the series, which is why it is not free.
    """
    if n_target is None:
        n_target = min(len(x) for x in obs)
    out = []
    for x in obs:
        idx = rng.choice(x.size, size=min(n_target, x.size), replace=False)
        out.append(float(np.min(x[idx])))
    return np.asarray(out)


# --------------------------------------------------------------------------
# Trend estimation
# --------------------------------------------------------------------------


def trend_per_decade(years: np.ndarray, index: np.ndarray):
    """OLS slope of the annual index on year, expressed as days/decade.

    Returns (slope_per_decade, ci_low, ci_high) using the textbook OLS CI --
    which is what phenology papers report, and is therefore the right thing to
    check the coverage of.
    """
    res = stats.linregress(years, index)
    slope = res.slope * 10.0
    # 95% CI on the slope, scaled to a decade
    tcrit = stats.t.ppf(0.975, df=len(years) - 2)
    half = tcrit * res.stderr * 10.0
    return slope, slope - half, slope + half


def analytic_min_bias_per_decade(
    n0: float,
    growth: float,
    sigma: float,
    n_years: int = 30,
    duration: float = 14.0,
    cap: int = 5000,
) -> float:
    """Closed-form approximation to the artifact in the first-date trend.

    The expected minimum of n draws follows Blom's order-statistic
    approximation,

        E[min_n] ~= mu_eff + sigma_eff * Phi^-1( 0.625 / (n + 0.25) )

    where the observed-date distribution is Normal(mu, sigma) convolved with
    Uniform(0, duration), so sigma_eff = sqrt(sigma^2 + duration^2/12) and
    mu_eff = mu + duration/2. With n_t = n0*exp(g*t) the expected first date
    declines in t even with mu fixed; we OLS-fit that curve over the window so
    the number is directly comparable to the simulated OLS trend.

    Returned as days/decade (negative = spurious advance).

    This exists so the simulation can be checked against theory rather than
    only against itself -- see tests/test_estimators.py.
    """
    t = np.arange(n_years)
    n_t = np.clip(np.round(n0 * np.exp(growth * t)), 1, cap)
    sigma_eff = np.sqrt(sigma**2 + duration**2 / 12.0)
    curve = sigma_eff * stats.norm.ppf(0.625 / (n_t + 0.25))
    res = stats.linregress(t, curve)
    return float(res.slope * 10.0)
