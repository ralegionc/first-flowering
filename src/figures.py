"""
Figures. Run after simulate.py (and, for fig 5-6, after the real-data arm).

Palette and mark conventions follow one system throughout: fixed categorical
hue order (never cycled), one axis per chart (no dual-axis), recessive grid,
legend always present for >=2 series with selective direct labels, sequential
magnitude on a single hue.
"""

from __future__ import annotations

import os
import sys

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phenology import LABELS  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")
FIGS = os.path.join(HERE, "..", "figures")

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#8a8880"
GRID = "#e4e3de"

# Fixed categorical order -- assigned by entity, never by rank.
SERIES = {
    "first": "#2a78d6",           # blue
    "q05": "#eb6834",             # orange
    "mean": "#1baf7a",            # aqua
    "norm_p05": "#eda100",        # yellow
    "weibull_onset": "#e87ba4",   # magenta
    "first_rarefied": "#4a3aa7",  # violet
    "q10": "#008300",             # green
    "weibull_mle": "#8a8880",     # neutral: shown for completeness, not a recommendation
}
SEQ = LinearSegmentedColormap.from_list("seq_blue", ["#eef4fc", "#2a78d6", "#10375f"])

mpl.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "semibold",
        "axes.labelsize": 10,
        "axes.labelcolor": INK2,
        "axes.edgecolor": GRID,
        "text.color": INK,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "lines.linewidth": 2.0,
        "figure.dpi": 200,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def _grid(ax, axis="y"):
    ax.grid(True, axis=axis, zorder=0)
    ax.set_axisbelow(True)


def _save(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    fig.savefig(path)
    plt.close(fig)
    print(f"  wrote figures/{name}")


def pct(growth):
    return (np.exp(np.asarray(growth, dtype=float)) - 1) * 100


# --------------------------------------------------------------------------
# Figure 0 -- the calibration check that has to come first
# --------------------------------------------------------------------------


def fig0():
    df = pd.read_csv(os.path.join(RESULTS, "fig0_null_calibration.csv"))
    order = ["first", "q05", "q10", "mean", "norm_p05", "weibull_onset", "first_rarefied"]
    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    _grid(ax, "x")
    ax.axvline(0, color=MUTED, lw=1.2, zorder=1)
    for i, est in enumerate(order):
        sub = df[df.estimator == est]
        y = np.full(len(sub), i) + np.linspace(-0.16, 0.16, len(sub))
        ax.scatter(
            sub.bias, y, s=26, color=SERIES[est], edgecolor=SURFACE, linewidth=1.2, zorder=3
        )
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([LABELS[e] for e in order])
    ax.invert_yaxis()
    ax.set_xlim(-1.2, 1.2)
    ax.set_xlabel("Estimated trend (days/decade)  —  true trend is exactly 0")
    ax.set_title("Figure 0.  Constant effort, static biology: nothing drifts")
    ax.text(
        0.99,
        0.04,
        "one dot per record-density level (n₀ = 5 … 250)",
        transform=ax.transAxes,
        ha="right",
        color=MUTED,
        fontsize=8.5,
    )
    _save(fig, "fig0_null_calibration.png")


# --------------------------------------------------------------------------
# Figure 1 -- the headline dose-response
# --------------------------------------------------------------------------


def fig1(df, n0=25):
    sub = df[(df.n0 == n0) & (df.true_shift_per_decade == 0.0)]
    show = ["first", "q05", "weibull_onset", "mean", "norm_p05"]
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    _grid(ax)
    ax.axhline(0, color=MUTED, lw=1.2, zorder=1)

    for est in show:
        s = sub[sub.estimator == est].sort_values("growth")
        ax.plot(
            pct(s.growth), -s.bias, color=SERIES[est], marker="o", ms=5,
            markeredgecolor=SURFACE, markeredgewidth=1.2, label=LABELS[est], zorder=3,
        )
    s = sub[sub.estimator == "first"].sort_values("growth")
    ax.plot(
        pct(s.growth), -s.analytic_bias, color=SERIES["first"], ls=(0, (4, 3)),
        lw=1.4, zorder=2, label="Closed form (Blom)",
    )

    for est, dy in [("first", 0.0), ("mean", 0.0)]:
        s = sub[sub.estimator == est].sort_values("growth")
        ax.annotate(
            LABELS[est],
            xy=(pct(s.growth.iloc[-1]), -s.bias.iloc[-1] + dy),
            xytext=(6, 0), textcoords="offset points", va="center",
            color=INK2, fontsize=9,
        )
    ax.set_xlabel("Observer-effort growth (% more records per year)")
    ax.set_ylabel("Spurious advance (days/decade)")
    ax.set_title(f"Figure 1.  Apparent advance with zero biological change (n₀ = {n0} records/yr)")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.margins(x=0.14)
    ax.text(
        0.5, -0.19,
        "Curves bend down past ~25%/yr because effort is capped at 5,000 records/yr: "
        "growth stops mid-series, so the artifact stops accumulating.\n"
        "Uncapped programmes stay on the rising limb — every number here is a lower bound.",
        transform=ax.transAxes, ha="center", va="top", color=MUTED, fontsize=8.5,
    )
    _save(fig, "fig1_spurious_advance_vs_growth.png")


# --------------------------------------------------------------------------
# Figure 2 -- the lookup surface
# --------------------------------------------------------------------------


def fig2(df):
    sub = df[(df.estimator == "first") & (df.true_shift_per_decade == 0.0)]
    piv = sub.pivot_table(index="n0", columns="growth", values="bias").sort_index(ascending=False)
    vals = -piv.values
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    im = ax.imshow(vals, cmap=SEQ, aspect="auto", vmin=0, vmax=max(vals.max(), 0.1))
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels([f"{p:.0f}%" for p in pct(piv.columns.values)])
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels(piv.index.values)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            v = vals[i, j]
            ax.text(
                j, i, f"{v:.1f}", ha="center", va="center", fontsize=9,
                color="#ffffff" if v > vals.max() * 0.55 else INK,
            )
    ax.set_xlabel("Observer-effort growth (% more records per year)")
    ax.set_ylabel("Records per year at series start (n₀)")
    ax.set_title("Figure 2.  Days/decade of advance you get for free (first-observation index)")
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label("Spurious advance (days/decade)", color=INK2)
    cb.outline.set_edgecolor(GRID)
    ax.set_xticks(np.arange(-0.5, piv.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, piv.shape[0]), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(which="minor", length=0)
    _save(fig, "fig2_lookup_surface.png")


# --------------------------------------------------------------------------
# Figure 3 -- artifact vs biology, for a published-size claim
# --------------------------------------------------------------------------


def fig3(df, claim=3.0):
    sub = df[(df.estimator == "first") & (df.true_shift_per_decade == 0.0)]
    combos = [(0.05, 25), (0.10, 25), (0.20, 25), (0.30, 10), (0.40, 10)]
    rows = []
    for g, n0 in combos:
        r = sub[(np.isclose(sub.growth, g)) & (sub.n0 == n0)]
        if len(r):
            rows.append((f"{pct(g):.0f}%/yr\nn₀={n0}", min(-float(r.bias.iloc[0]), claim)))
    labels = [r[0] for r in rows]
    art = np.array([r[1] for r in rows])
    bio = claim - art

    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    _grid(ax)
    x = np.arange(len(labels))
    ax.bar(x, art, width=0.62, color=SERIES["first"], label="Attributable to effort growth", zorder=3)
    ax.bar(
        x, bio, width=0.62, bottom=art + 0.04, color="#c9c8c2",
        label="Remaining for biology", zorder=3,
    )
    for xi, a in zip(x, art):
        ax.text(xi, a / 2, f"{a:.1f}", ha="center", va="center", color="#ffffff", fontsize=9.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("Days/decade")
    ax.set_title(f"Figure 3.  Decomposing a reported {claim:.0f} days/decade advance")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    _save(fig, "fig3_artifact_share.png")


# --------------------------------------------------------------------------
# Figure 4 -- the fixes, and what they cost
# --------------------------------------------------------------------------


def fig4(df, n0=25):
    sub = df[(df.n0 == n0) & (df.true_shift_per_decade == -2.0)]
    show = ["first", "first_rarefied", "norm_p05", "mean"]
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.3))

    ax = axes[0]
    _grid(ax)
    ax.axhline(-2.0, color=MUTED, lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.text(
        0.98, 0.92, "true trend = −2.0 d/decade", transform=ax.transAxes,
        color=MUTED, fontsize=9, ha="right", va="center",
    )
    for est in show:
        s = sub[sub.estimator == est].sort_values("growth")
        ax.plot(
            pct(s.growth), s.mean_trend, color=SERIES[est], marker="o", ms=5,
            markeredgecolor=SURFACE, markeredgewidth=1.2, label=LABELS[est], zorder=3,
        )
    ax.set_xlabel("Effort growth (%/yr)")
    ax.set_ylabel("Estimated trend (days/decade)")
    ax.set_title("Accuracy")
    ax.legend(frameon=False, fontsize=9, loc="lower left")

    ax = axes[1]
    _grid(ax)
    for est in show:
        s = sub[sub.estimator == est].sort_values("growth")
        ax.plot(
            pct(s.growth), s.sd_trend, color=SERIES[est], marker="o", ms=5,
            markeredgecolor=SURFACE, markeredgewidth=1.2, label=LABELS[est], zorder=3,
        )
    ax.set_xlabel("Effort growth (%/yr)")
    ax.set_ylabel("SD of estimated trend (days/decade)")
    ax.set_title("Precision (the cost of the fix)")
    ax.legend(frameon=False, fontsize=9)

    fig.suptitle(
        f"Figure 4.  Three ways out, and what each costs (n₀ = {n0})",
        fontsize=12, fontweight="semibold", x=0.02, ha="left",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    _save(fig, "fig4_fixes_and_costs.png")


# --------------------------------------------------------------------------
# Figure 5 -- CI coverage: the false-confidence panel
# --------------------------------------------------------------------------


def fig5(df, n0=25):
    sub = df[(df.n0 == n0) & (df.true_shift_per_decade == -2.0)]
    show = ["first", "q05", "mean", "norm_p05", "first_rarefied"]
    fig, ax = plt.subplots(figsize=(7.6, 4.3))
    _grid(ax)
    ax.axhline(0.95, color=MUTED, lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.text(0.015, 0.955, "nominal 95%", transform=ax.transAxes, color=MUTED, fontsize=9, va="bottom")
    for est in show:
        s = sub[sub.estimator == est].sort_values("growth")
        ax.plot(
            pct(s.growth), s.coverage, color=SERIES[est], marker="o", ms=5,
            markeredgecolor=SURFACE, markeredgewidth=1.2, label=LABELS[est], zorder=3,
        )
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Effort growth (%/yr)")
    ax.set_ylabel("95% CI coverage of the true trend")
    ax.set_title("Figure 5.  Reported confidence intervals stop containing the truth")
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    _save(fig, "fig5_ci_coverage.png")


# --------------------------------------------------------------------------
# Figure 6 -- the record-stream arm
# --------------------------------------------------------------------------


def fig6(label="standin", truth=None):
    ipath = os.path.join(RESULTS, f"{label}_annual_index.csv")
    spath = os.path.join(RESULTS, f"{label}_estimator_spread.csv")
    if not (os.path.exists(ipath) and os.path.exists(spath)):
        print("  (skipping fig6: run the real-data arm first)")
        return
    idx = pd.read_csv(ipath)
    spread = pd.read_csv(spath)

    fig, axes = plt.subplots(
        3, 1, figsize=(7.8, 8.2), gridspec_kw={"height_ratios": [1.5, 0.8, 1.4]}
    )

    ax = axes[0]
    _grid(ax)
    for est in ["first", "q05", "mean", "norm_p05"]:
        if est in idx:
            ax.plot(idx.year, idx[est], color=SERIES[est], marker="o", ms=3.5,
                    markeredgecolor=SURFACE, markeredgewidth=0.8, label=LABELS[est], zorder=3)
    ax.set_ylabel("Day of year")
    ax.set_title("Annual index, same records, four estimators")
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo - 0.32 * (hi - lo), hi)
    ax.legend(frameon=False, fontsize=9, ncol=2, loc="lower left")

    ax = axes[1]
    _grid(ax)
    ax.bar(idx.year, idx.n_records, color="#c9c8c2", zorder=3, width=0.7)
    ax.set_yscale("log")
    ax.set_ylabel("Records/yr (log)")
    ax.set_title("Observer effort")

    ax = axes[2]
    _grid(ax, "x")
    sp = spread.sort_values("trend_days_per_decade")
    ypos = np.arange(len(sp))
    for y, r in zip(ypos, sp.itertuples()):
        c = SERIES.get(r.estimator, MUTED)
        ax.plot([r.ci_low, r.ci_high], [y, y], color=c, lw=2.4, solid_capstyle="round", zorder=3)
        ax.scatter([r.trend_days_per_decade], [y], s=42, color=c,
                   edgecolor=SURFACE, linewidth=1.4, zorder=4)
    ax.axvline(0, color=MUTED, lw=1.2, zorder=1)
    if truth is not None:
        ax.axvline(truth, color=INK, lw=1.3, ls=(0, (4, 3)), zorder=2)
        ax.annotate(
            f"truth = {truth:+.1f}", xy=(truth, len(sp) - 0.4), xytext=(4, 0),
            textcoords="offset points", color=INK, fontsize=9, va="center",
        )
    ax.set_yticks(ypos)
    ax.set_yticklabels([LABELS.get(e, e) for e in sp.estimator])
    ax.set_xlabel("Estimated trend (days/decade), 95% CI")
    ax.set_title("Estimator spread on the same record stream")

    fig.suptitle(
        "Figure 6.  One record stream, eight defensible answers",
        fontsize=12, fontweight="semibold", x=0.02, ha="left",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    _save(fig, f"fig6_{label}_estimator_spread.png")


def main():
    print("[figures]")
    fig0()
    df = pd.read_csv(os.path.join(RESULTS, "sweep_main.csv"))
    fig1(df)
    fig2(df)
    fig3(df)
    fig4(df)
    fig5(df)
    # the stand-in has a known baked-in answer; real data does not
    fig6("standin", truth=-1.5)


if __name__ == "__main__":
    main()
