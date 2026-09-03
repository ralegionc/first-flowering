"""
Tests that have to pass before any result in this repo means anything.

The load-bearing one is test_constant_effort_is_unbiased: if the estimators
drift when effort is FLAT and biology is static, then the whole paper is
measuring a bug rather than a sampling artifact.

  python -m pytest tests/ -q
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from phenology import (  # noqa: E402
    ESTIMATORS,
    analytic_min_bias_per_decade,
    effort_by_year,
    est_first,
    est_mean,
    est_norm_p05,
    rarefied_first,
    simulate_series,
    trend_per_decade,
)


def _trend(rng, growth, n0, true_shift, estimator, reps=120, n_years=30):
    fn = ESTIMATORS[estimator]
    slopes = []
    for _ in range(reps):
        years, obs, _, _ = simulate_series(
            rng, n_years=n_years, n0=n0, growth=growth, true_shift_per_year=true_shift
        )
        slopes.append(trend_per_decade(years, np.array([fn(x) for x in obs]))[0])
    return float(np.mean(slopes))


# --------------------------------------------------------------------------
# Figure 0 discipline: nothing may drift when nothing is changing.
# --------------------------------------------------------------------------


@pytest.mark.parametrize("estimator", list(ESTIMATORS))
def test_constant_effort_is_unbiased(estimator):
    rng = np.random.default_rng(7)
    bias = _trend(rng, growth=0.0, n0=50, true_shift=0.0, estimator=estimator)
    assert abs(bias) < 0.6, f"{estimator} drifts {bias:+.3f} d/decade at constant effort"


@pytest.mark.parametrize("estimator", ["mean", "q05", "q10", "norm_p05"])
def test_recovers_true_shift_at_constant_effort(estimator):
    rng = np.random.default_rng(8)
    got = _trend(rng, growth=0.0, n0=100, true_shift=-0.3, estimator=estimator)
    assert abs(got - (-3.0)) < 0.6, f"{estimator} got {got:+.2f}, expected -3.0"


# --------------------------------------------------------------------------
# The core claim.
# --------------------------------------------------------------------------


def test_first_date_advances_under_effort_growth_alone():
    """Zero biological change + growing effort => apparent advance."""
    rng = np.random.default_rng(9)
    bias = _trend(rng, growth=0.30, n0=10, true_shift=0.0, estimator="first")
    assert bias < -1.0, f"expected a clear spurious advance, got {bias:+.2f}"


def test_mean_is_robust_where_first_is_not():
    rng = np.random.default_rng(10)
    b_first = _trend(rng, growth=0.30, n0=10, true_shift=0.0, estimator="first")
    b_mean = _trend(rng, growth=0.30, n0=10, true_shift=0.0, estimator="mean")
    assert abs(b_mean) < abs(b_first) / 3


def test_rarefaction_removes_the_artifact():
    rng = np.random.default_rng(11)
    naive, rare = [], []
    for _ in range(120):
        years, obs, _, _ = simulate_series(
            rng, n_years=30, n0=10, growth=0.30, true_shift_per_year=0.0
        )
        naive.append(trend_per_decade(years, np.array([est_first(x) for x in obs]))[0])
        rare.append(trend_per_decade(years, rarefied_first(rng, obs))[0])
    assert abs(np.mean(rare)) < abs(np.mean(naive)) / 3


# --------------------------------------------------------------------------
# Theory check: the simulation must agree with the closed form.
# --------------------------------------------------------------------------


@pytest.mark.parametrize("growth,n0", [(0.10, 25), (0.20, 25), (0.30, 10)])
def test_simulation_matches_closed_form(growth, n0):
    """E[min of n] ~= mu - sigma*sqrt(2 ln n) predicts the artifact size."""
    rng = np.random.default_rng(12)
    sim = _trend(rng, growth=growth, n0=n0, true_shift=0.0, estimator="first", reps=200)
    theory = analytic_min_bias_per_decade(n0, growth, sigma=12.0, n_years=30, duration=14.0)
    assert abs(sim - theory) < 0.5, f"sim {sim:+.2f} vs theory {theory:+.2f}"


# --------------------------------------------------------------------------
# Plumbing.
# --------------------------------------------------------------------------


def test_rarefaction_target_is_the_smallest_year():
    """Rarefaction must actually subsample -- at constant effort it is a no-op,
    which is correct but means Figure 0 does not exercise this path."""
    rng = np.random.default_rng(16)
    obs = [rng.normal(120, 12, n) for n in (20, 200, 2000)]
    idx = rarefied_first(rng, obs)
    naive = np.array([est_first(x) for x in obs])
    assert np.all(idx >= naive - 1e-9)
    # the two big years should be pulled up towards the small year's level
    assert idx[1] > naive[1] and idx[2] > naive[2]
    flat = [rng.normal(120, 12, 50) for _ in range(3)]
    assert np.allclose(rarefied_first(rng, flat), [est_first(x) for x in flat])


def test_effort_growth_and_cap():
    n = effort_by_year(30, n0=100, growth=0.5, cap=5000)
    assert n[0] == 100 and n.max() == 5000 and np.all(np.diff(n) >= 0)


def test_norm_p05_is_effort_invariant():
    rng = np.random.default_rng(13)
    small = np.mean([est_norm_p05(rng.normal(120, 12, 30)) for _ in range(400)])
    big = np.mean([est_norm_p05(rng.normal(120, 12, 3000)) for _ in range(400)])
    assert abs(small - big) < 1.0


def test_first_is_not_effort_invariant():
    rng = np.random.default_rng(14)
    small = np.mean([est_first(rng.normal(120, 12, 30)) for _ in range(400)])
    big = np.mean([est_first(rng.normal(120, 12, 3000)) for _ in range(400)])
    assert big < small - 5.0


def test_mean_unaffected_by_sample_size():
    rng = np.random.default_rng(15)
    small = np.mean([est_mean(rng.normal(120, 12, 30)) for _ in range(400)])
    big = np.mean([est_mean(rng.normal(120, 12, 3000)) for _ in range(400)])
    assert abs(small - big) < 1.0
