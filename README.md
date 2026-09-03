# First flowering is advancing. So is the number of people looking.

**How much of a reported phenological advance is produced by observer effort alone — and what to use instead.**

---

## Recommendation

**Stop estimating phenological trends from first-observation dates.** Use the mean date, or a model-based low quantile, and report your effort growth rate next to your trend. If you must keep first dates — for continuity with a historical series — rarefy every year to a common sample size before computing them.

The reason is not that first dates are noisy. It is that they are *biased in a specific direction that mimics the finding*: the minimum of a sample falls as the sample grows, so an index built on first observations advances every year that more people are looking, with no biological change whatsoever.

At effort growth rates typical of citizen-science record streams, that artifact is **the same size as the published effect**:

| Effort growth | Records/yr at series start | Spurious advance | Share of a reported 3 d/decade claim |
|---|---|---|---|
| +5%/yr | 25 | **2.4 days/decade** | 81% |
| +11%/yr | 25 | **4.6 days/decade** | 153% |
| +22%/yr | 25 | **7.6 days/decade** | 254% |
| +22%/yr | 250 | **3.7 days/decade** | 124% |
| +49%/yr | 250 | **2.6 days/decade** | 85% |

Full grid in [`results/lookup_table.csv`](results/lookup_table.csv) and Figure 2.

And it is not a wide-error-bars problem — it is a confidently-wrong problem. At +11%/yr growth and 25 records/year, **88% of simulated series with exactly zero biological change report a statistically significant advance**. When a real advance of 2 days/decade is present, the 95% confidence interval of the first-date trend contains the truth **16% of the time** at +11%/yr, and **0% of the time** at +22%/yr (Figure 5).

---

## What this repo is

A simulation study with known ground truth, plus a pipeline that applies the same estimators to a real record stream.

The split is deliberate and it is the honest part of the design. Effort and climate both trend upward over the same decades, so **in observational records the two are collinear and cannot be separated** — that is the whole problem, and no amount of cleverness on the observed data fixes it. So:

- **The simulation carries every causal claim.** Truth is known because we set it.
- **The record-stream arm carries no causal claim.** It shows the *spread*: how far apart defensible estimators land on the same data.

---

## Evidence

### Figure 0 first: nothing drifts when nothing is changing

![Figure 0](figures/fig0_null_calibration.png)

Constant effort, static biology, all seven estimators, six record densities. Maximum absolute bias **0.12 days/decade**, CI coverage 0.95. (Rarefaction is the identity function when effort is flat — every year already has the same *n* — so that row duplicates the first-observation row here by construction; it is exercised properly in Figure 4 and in `test_rarefaction_removes_the_artifact`.) If this panel had failed, everything downstream would be measuring a bug.

### The dose-response

![Figure 1](figures/fig1_spurious_advance_vs_growth.png)

The dashed line is not a fit — it is the closed form. For *n* draws, the expected minimum follows Blom's order-statistic approximation

$$\mathbb{E}[\min_n] \approx \mu_{\text{eff}} + \sigma_{\text{eff}}\,\Phi^{-1}\!\left(\tfrac{0.625}{n + 0.25}\right), \qquad n_t = n_0 e^{gt}$$

so the expected first date declines like the square root of log effort. Simulation and theory agree to within **0.25 days/decade** across the whole grid (0.18 on the zero-true-shift cells), against a Monte-Carlo standard error of about 0.07 and a mean signed gap of −0.02 — i.e. consistent with replication noise. The tests assert 0.5 at three points in the grid, which is the strongest available evidence that the simulation is measuring the sampling artifact and not an implementation quirk.

The practical shape of that curve matters: the artifact is **concave in effort**. Going from 5 to 50 records/year buys you far more protection than going from 50 to 250 — and past that the closed form says the returns keep shrinking like √log n. Small, growing programmes are the most exposed.

### The correction the field already uses does not correct this

Weibull-family "corrected first dates" are the standard fix in the phenology literature, and they are aimed at a different problem — recovering true onset from a *fixed* sample. Under effort growth they inherit almost the entire artifact:

| Effort growth (n₀ = 25) | First observation | Weibull onset (Cooke) | Mean date |
|---|---|---|---|
| +5%/yr | 2.4 | 2.5 | −0.1 |
| +11%/yr | 4.6 | 4.5 | 0.1 |
| +22%/yr | 7.6 | 7.4 | 0.0 |

*(spurious advance, days/decade, zero true change)*

It also costs precision: SD of the trend estimate 1.9 days/decade versus 1.4 for the raw first date and 0.9 for the mean. **It is a more expensive way to get the same wrong answer.** This is the finding in the repo I'd most want a reviewer to check, and the code for it is thirty lines in `src/phenology.py`.

Why it fails is visible in `src/diagnostics.py` → [`results/weibull_clamp_rate.csv`](results/weibull_clamp_rate.csv): the Cooke estimator returns a value that has to be clamped back to the observed minimum **60–68% of the time**, at every sample size from 5 to 5,000. So in two runs out of three it *is* the first-observation date, and the third run extrapolates a median of only 0.6–1.6 days below it — with a 95th percentile past 18 days, which is where its extra variance comes from. It cannot undo an effort trend because most of the time it does not move at all.

### The fixes, and what they cost

![Figure 4](figures/fig4_fixes_and_costs.png)

All numbers below are the same slice the figure plots: n₀ = 25, +22%/yr effort growth, **true trend −2.0 days/decade**. "Excess advance" is how much earlier than the truth the estimator lands.

| Estimator | Excess advance (d/decade) | SD of trend | CI coverage | Verdict |
|---|---|---|---|---|
| Mean date | 0.1 | **0.90** | 0.94 | Unbiased *and* most precise. Use this. |
| Model-based 5th pct | 0.1 | 0.97 | 0.93 | Use if you need an early-season quantity. |
| 10th percentile | 0.4 | 0.99 | 0.91 | Fine above ~50 records/yr. |
| 5th percentile | 0.6 | 1.04 | 0.87 | Mildly biased below ~50 records/yr — at small *n* a sample quantile is partly a minimum. |
| First obs, rarefied | 0.1 | 1.62 | 0.93 | Unbiased, but 80% wider intervals: your precision is set by your worst year. |
| First observation | **7.7** | 1.40 | **0.00** | Do not use on a series with growing effort. |
| Weibull onset | **7.6** | 1.94 | **0.07** | Does not fix the problem it is reached for. |

The headline here is that **the recommended fix is free**. The mean date is not a conservative compromise that trades power for safety — it is simultaneously unbiased and the most precise estimator in the set, because it uses every record instead of one.

### What that means for a published claim

![Figure 3](figures/fig3_artifact_share.png)

Read as a decomposition: for a study reporting a 3 days/decade advance from first dates, the blue block is what its own effort growth would have produced with static biology. Above ~10%/yr growth there is nothing left for biology to explain.

### Confidence intervals stop covering

![Figure 5](figures/fig5_ci_coverage.png)

This is the panel that turns a methods note into a decision problem. A trend whose CI covers truth 0% of the time is not a weak result; it is a confident wrong one, and it will pass peer review because the *p*-value is small.

### One record stream, eight defensible answers

![Figure 6](figures/fig6_standin_estimator_spread.png)

Same records, same window, different published-standard estimators: the trend ranges from **−9.9 to −0.02 days/decade**, a spread of **9.9 days/decade** — roughly three times the size of the effect the field reports. The first-date estimate is significant; the mean-date estimate is not.

⚠️ **The stream in that figure is `data/SYNTHETIC_standin_records.csv`, not real observations.** The analysis container for this build had no outbound network access, so the shipped example uses a labelled synthetic stream with a true shift of −1.5 days/decade baked in (dashed line in the bottom panel). Its value is that you can see which estimators land on the truth: the mean, the model-based quantile, and the rarefied first date all cover −1.5; the raw first date and the Weibull correction exclude it with confidence.

**To run it on real data** (one command, nothing downstream changes):

```bash
python src/fetch_inaturalist.py --taxon-id 47602 --place-id 1 --year-min 1990 --out data/records.csv
python src/real_data.py --csv data/records.csv --label prunus --min-records-per-year 20
python src/figures.py
```

`src/real_data.py` also prints your fitted effort growth rate — that is the number you take into the lookup table.

---

## What would have to be true for this to be wrong

Stated plainly, because the result is only as good as its weakest assumption:

1. **If detection is effort-saturated, the artifact shrinks.** The model assumes each new record is an independent draw from the season's distribution. If a programme is already so dense that the earliest flowering individual is found every year regardless, more observers add nothing and the bias goes away. That is a defensible description of some intensively-monitored sites — and a poor description of citizen-science streams, where record counts have grown by orders of magnitude.

2. **If effort growth is concentrated late in the season, the sign could flip.** We grow effort uniformly across the season. If new observers cluster in mid-summer, the early tail is not better sampled and first dates are stable. This is testable on real data (records-per-day-of-year by year) and is the first thing I would check before applying these numbers to a specific dataset.

3. **The interannual noise term matters for the CI results but not the bias results.** Bias is a property of the estimator; coverage depends on how much year-to-year weather variance there is. We use 4 days SD. Larger noise widens intervals and raises coverage; it does not remove the bias.

4. **The effort cap makes every number here a lower bound.** Records/year are capped at 5,000, so in the fastest-growing cells effort saturates part-way through the series and the artifact stops accumulating — that is why the curves in Figure 1 bend down past ~25%/yr. Real uncapped growth stays on the rising limb.

5. **The generative model is Gaussian onset convolved with a uniform flowering window.** A heavier left tail would make the minimum drift *faster*; a hard early bound would make it drift slower. The closed form tells you how to rescale: the artifact is proportional to σ_eff, so a population with twice the onset spread has twice the artifact.

---

## Reproducing

```bash
pip install -r requirements.txt
./run_all.sh          # tests, sweep (~15 min), stand-in, figures
```

Or step by step:

```bash
python -m pytest tests/ -q         # 20 tests, ~7s -- run these first
python src/simulate.py             # the sweep -> results/*.csv
python src/make_standin.py         # labelled synthetic record stream
python src/real_data.py --csv data/SYNTHETIC_standin_records.csv --label standin
python src/figures.py              # -> figures/*.png
```

### Layout

```
src/phenology.py          generative model, 7 estimators, closed form
src/simulate.py           the sweep: 108 cells x 400 reps
src/real_data.py          apply every estimator to a real record stream
src/fetch_inaturalist.py  pull flowering-annotated observations (needs network)
src/make_standin.py       build the labelled synthetic stand-in
src/figures.py            all figures
src/diagnostics.py        Weibull/Cooke clamping-rate diagnostic
tests/test_estimators.py  20 tests, including the theory check
results/                  fig0_null_calibration, sweep_main, lookup_table, weibull_clamp_rate, stand-in outputs
figures/                  the seven figures (fig0-fig6)
```

### Design of the sweep

30-year series; onset SD 12 days; flowering window 14 days; interannual weather SD 4 days; effort growth 0–49%/yr; starting density 5–250 records/year; true shifts of 0, −2, −4 days/decade; 400 replicates per cell; OLS trend with the textbook CI, which is what the literature reports and therefore the thing whose coverage is worth checking.

---

## Tests

The load-bearing ones:

- `test_constant_effort_is_unbiased` — every estimator, flat effort, static biology, |bias| < 0.6 d/decade.
- `test_first_date_advances_under_effort_growth_alone` — the core claim.
- `test_simulation_matches_closed_form` — simulated artifact matches Blom's approximation within 0.5 d/decade at three points in the grid. This is the one that would catch a subtly wrong simulator.
- `test_rarefaction_removes_the_artifact` / `test_norm_p05_is_effort_invariant` — the fixes actually fix it.

---

## Scope

This repo characterises estimators. It does **not** claim that any published phenological advance is an artifact, and it does not estimate how much of the real literature is affected — that would require going dataset by dataset and asking what each one's effort trajectory was. What it provides is the conversion factor for doing that: given a study's effort growth and record density, how many days per decade of its reported advance are available for free.

The direction of the biological signal is not in question here. Warming advances flowering; that is established on data this problem does not touch (fixed-protocol networks, herbarium series with stable collection intensity, satellite green-up). The question is whether *volunteer-record-based* estimates of the magnitude are measuring biology or measuring their own growth — and for first-date indices at realistic growth rates, the answer is that the two are the same size.
