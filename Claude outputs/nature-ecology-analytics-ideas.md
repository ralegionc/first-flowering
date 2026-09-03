# Nature-Based Analytics Project Ideas

*Compiled August 2026. Laptop-scale. Ecology, conservation, and environmental data — same house rules as the other idea docs: simulate when the object of study is a method, use real public data when the object is a decision under ambiguity, and score on the decision, never on the fit.*

---

## Why this domain is unusually good for a portfolio

Three reasons, and they're worth stating in the README of whatever you build.

**The data is genuinely open and genuinely enormous.** GBIF, eBird, iNaturalist, Sentinel-2, Landsat, GEDI, NEON, USGS gauges, PRISM — hundreds of millions of records, no access negotiation, no NDA. You get warehouse-scale data without a warehouse, which is exactly the structural problem the applied-analytics docs kept working around.

**The bias is documented but unquantified at the decision level.** Everyone in ecology knows citizen-science data is spatially biased toward roads, cities, and weekends ([npj Biodiversity's review](https://www.nature.com/articles/s44185-023-00014-6), [MDPI on GBIF record quality](https://www.mdpi.com/2673-7159/6/2/40)). What almost nobody publishes is whether correcting for it **changes which places get protected**. That gap is the same gap Batch 1 exploited in experimentation, and it's wider here.

**The decisions are real and the units are meaningful.** Hectares protected, credits issued, species listed, dollars allocated. You never have to invent a business framing — the decision is already sitting there, made by an agency or a registry, usually on evidence that hasn't been stress-tested.

⚡ = laptop, free tier, no GPU.

---

## 1. ⚡ Does bias correction change which land gets protected?

**The question.** Species distribution models built on GBIF/eBird occurrence data feed directly into conservation prioritization — Zonation, Marxan, agency spatial plans. The occurrence data is heavily biased toward accessible places. The literature's response has been a steady stream of correction methods (target-group backgrounds, spatial thinning, effort offsets, and now [El-Gabbas et al.'s global taxon-stratified sampling-effort layer](https://onlinelibrary.wiley.com/doi/10.1111/ddi.70205)), each validated on **model performance metrics**.

AUC is not a decision. **Prioritization output is.** If the corrected and uncorrected models select 85% the same hectares, the correction literature is methodologically interesting and practically irrelevant. If they select 40% the same hectares, every existing plan built on uncorrected data is suspect. Nobody has published that number.

**Design.** Pick one taxon and one region with dense GBIF coverage. Fit SDMs (MaxEnt via `elapid`, or gradient boosting) under four regimes: raw, spatially thinned, target-group background, and effort-offset using the sampling-effort layer. Feed each into a simple, transparent prioritization — greedy top-N% by predicted suitability, plus a complementarity-based selection.

**Primary metric.** **Spatial overlap of the selected reserve network** (Jaccard on selected cells) across correction regimes, at 10/17/30% area targets. Secondary: species-representation shortfall — how many species fall below their target under a network chosen from raw data but evaluated against the corrected surface.

**Trap.** Evaluating the corrected model against biased held-out data will make correction look worse than doing nothing, because the test set shares the bias. You need either a systematically-surveyed independent dataset (BBS routes, NEON plots, atlas squares) as the evaluation layer, or an explicit simulation with known truth. Say which, up front — this choice determines the entire result.

**Cost.** ⚡ Laptop. The download is the slow part.

**Deliverable.** *"At a 30% area target, reserve networks selected from raw versus effort-corrected occurrence data share only X% of their hectares, and the raw-data network leaves N species below representation targets. Bias correction is not a model-quality refinement; it changes the map."*

---

## 2. ⚡ How much of the observed phenology shift is more observers?

**The question.** "First flowering is N days earlier than in the 1980s" and "first arrival dates have advanced" are among the most cited climate-impact findings, and many rest on **first-observation dates** from volunteer records. First-observation statistics are pathologically sensitive to effort: with more observers, you sample the early tail of the same distribution sooner, and the date advances with zero biological change.

Ecologists know this. The correction is usually a covariate or a switch to mean-date estimators. What's missing is the practitioner-facing number: **how much apparent advance does effort growth alone generate, at realistic effort trajectories?**

**Design.** Two halves. (a) Simulation: fixed true phenological distribution, effort growing at observed rates (iNaturalist's record growth is steep and documented), estimate apparent shift under first-date, 5th-percentile, mean-date, and occupancy-style estimators. (b) Real data: one well-recorded taxon, estimate the shift with each estimator, and show the spread.

**Primary metric.** **Days of spurious advance per decade attributable to effort growth**, per estimator. The deliverable artifact is a lookup: given your effort growth rate and record density, how much of your headline shift is artifact.

**Trap.** Effort and climate both trend upward over the same decades, so they're collinear — you cannot cleanly separate them in the real-data half, and pretending otherwise is the error you're writing about. The simulation is what carries the causal claim; the real data shows the estimator spread. Keep those roles distinct and say so.

**Cost.** ⚡ Laptop.

**Deliverable.** *"At iNaturalist's observed effort growth, first-observation date advances 2.8 days/decade with no underlying change. Published shifts of 3–5 days/decade estimated this way are consistent with anywhere from zero to full biological signal. Mean-date and occupancy estimators are robust; here's the conversion table for reinterpreting existing first-date results."*

---

## 3. Map disagreement as a carbon-credit risk: how much do biomass products differ where it matters?

**The question.** Forest carbon projects and national REDD+ reporting increasingly lean on wall-to-wall remote-sensing biomass products. Multiple global and regional products exist, built from different sensors and calibration, and [reviews of RS-based carbon estimation](https://doi.org/10.3390/f17040503) are candid that uncertainty is large — but uncertainty is reported as global RMSE against plot data.

The decision-relevant question is different: **at the scale of an actual project polygon, how much does the choice of product change the credited stock and the detected change?** A 20% global RMSE that's spatially correlated within a project area is a very different problem from one that averages out.

**Design.** Take a set of real project-scale polygons (public REDD+ project boundaries, or synthetic polygons stratified by size and forest type). Overlay 3+ open biomass/canopy products plus GEDI footprints. Compute stock and period-over-period change per polygon under each product.

**Primary metric.** **Spread in implied credits** (max−min across products as % of mean) by polygon size, and — the sharper number — **sign-disagreement rate on stock change**: the share of polygons where products disagree about whether carbon went up or down.

**Trap.** Products differ in definition (AGB vs. total, canopy height vs. biomass, different years) before they differ in accuracy. Harmonize explicitly and document every conversion; an unharmonized comparison manufactures disagreement and a reviewer will spot it instantly. Also: small polygons will look terrible for trivial reasons — report as a function of area rather than a single headline.

**Cost.** Moderate. Raster work on a laptop is fine at project scale; use STAC + `rioxarray`, subset aggressively, avoid full-tile downloads.

**Deliverable.** *"For polygons under 5,000 ha, implied carbon stock varies by X% across three open products, and the products disagree on the *direction* of five-year change in Y% of polygons. Any crediting methodology that doesn't name its product is not specifying its own answer."*

---

## 4. ⚡ Do protected areas work, or does the matching specification decide?

**The question.** "Protected areas reduce deforestation by X%" is a standard causal claim, produced by matching protected pixels to unprotected controls on elevation, slope, distance to road, distance to city. It underpins real funding decisions. The identifying assumption is that matching removes the fact that **protection is assigned to places nobody wanted to clear anyway** — the single strongest confounder in the field.

**How much of the published effect survives reasonable variation in the matching specification?** This is a specification-curve analysis, which is standard in economics and essentially absent in conservation science.

**Design.** One region, one period. Global Forest Change (Hansen) for the outcome, WDPA for treatment, standard covariate stack. Then enumerate the researcher-degrees-of-freedom: caliper width, with/without replacement, matching vs. propensity weighting vs. a regression discontinuity on protected-area boundaries, covariate set, buffer around boundaries, and the definition of "deforestation" (any loss vs. loss above a canopy threshold). Run all of them.

**Primary metric.** **The specification curve**: distribution of the estimated avoided-deforestation effect across all defensible specs, ordered, with the share that cross zero. Plus the decision version: how many of the region's protected areas would be classified "effective" versus "not" depending only on specification.

**Trap.** Don't include indefensible specs to widen the curve. Write the admissibility rule first — a spec is in only if you can name a paper or a plausible analyst who would choose it — and publish the rejected ones with reasons. (Same discipline as the metric-definition audit in the applied-analytics doc; this is that idea's ecological cousin.)

**Cost.** ⚡ Laptop, with care — sample pixels rather than using all of them, and say how.

**Deliverable.** *"Across 240 defensible specifications, the estimated avoided-deforestation effect ranges from 4% to 31%, and 18% of specifications include zero. The RD-on-boundaries family gives systematically smaller effects than matching. Effectiveness rankings of individual PAs are unstable — 40% change tercile depending on spec."*

---

## 5. ⚡ The confidence threshold nobody tunes: bioacoustic monitoring end to end

**The question.** Passive acoustic monitoring plus an off-the-shelf classifier (BirdNET and successors) is now the cheapest way to monitor birds and bats at scale, and it's being deployed by agencies and NGOs who take the default confidence threshold as given. That threshold silently sets the false-positive and false-negative rates that feed into occupancy models, which feed into **population trend estimates**, which feed into listing and funding decisions.

**A threshold chosen for classifier precision is not the threshold that minimizes trend error.** Occupancy models can absorb false negatives (that's what detection probability is *for*) but false positives bias occupancy upward and are much more damaging. So the optimum is usually far more conservative than the default — and the whole chain from threshold to trend has, as far as I can tell, never been published end to end.

**Design.** Public annotated soundscape data for validation. Run the classifier across thresholds, propagate detections into a single-season and a multi-season occupancy model, and then into a trend estimate over simulated years with a known true decline injected.

**Primary metric.** **Bias and power of the trend estimate** as a function of confidence threshold — specifically, the probability of detecting a true 30% decline (the IUCN-relevant magnitude) and the false-alarm rate under a true no-change scenario. Report the threshold that maximizes correct listing decisions, not the one that maximizes classifier F1.

**Trap.** False positives in acoustic data are not random — they concentrate in specific confusable species pairs and specific noise conditions, so they're correlated across sites and seasons and will *not* average out. Model them as correlated; an i.i.d. false-positive assumption makes the whole problem disappear artificially.

**Cost.** ⚡ Inference on a laptop is slow but feasible; subsample the soundscape. The occupancy models are cheap.

**Deliverable.** *"At the default confidence threshold, occupancy is biased upward by X and the probability of detecting a true 30% decline over 5 years is 0.34. At a threshold of Y, power rises to 0.71 despite fewer detections, because false positives were flattening the trend. The default setting is optimized for a metric no decision uses."*

---

## 6. ⚡ How long until a monitoring program can see the decline it exists to catch?

**The question.** Long-term monitoring programs — breeding bird surveys, butterfly transects, stream macroinvertebrates — are funded to detect population declines. IUCN criteria hinge on a 30% decline over 10 years or three generations. Programs are almost never designed with an explicit power analysis against that specific threshold, and the ones that publish trends rarely state their minimum detectable trend.

The result is the ecological version of the guardrail problem from the applied-analytics doc: **"no significant decline" overwhelmingly means "no power," and the species keeps being treated as stable.**

**Design.** Simulate monitoring programs with realistic structure: site count, visits per year, observer turnover, detection probability well below 1, overdispersed counts, and site-level random effects. Inject true declines from 0 to 50% per decade. Fit what programs actually fit — a GLMM trend, and a state-space/N-mixture alternative. Sweep program design parameters and duration.

**Primary metric.** **Years-to-detection** of a true 30%/decade decline at 80% power, per design. Then invert it into the artifact programs need: a design table trading sites against visits against years at fixed cost, since more sites and more visits per site are not interchangeable when detection probability is low.

**Trap.** Assuming perfect detection makes everything look feasible and is the exact assumption that fails in the field. Detection probability well under 1, varying by observer and year, is the interesting regime — put it in the default arm, not a robustness check. Also model observer turnover explicitly; it's a large and usually ignored variance source.

**Cost.** ⚡ Pure simulation. `numpy` + `statsmodels`, or `pymc` for the state-space arm.

**Deliverable.** *"A program with 50 sites and 2 visits per year needs 14 years to detect a 30%/decade decline at 80% power. At a fixed budget, moving from 50 sites × 2 visits to 30 sites × 4 visits cuts that to 9 years, because detection probability, not site count, is binding. Programs reporting 'no significant trend' at year 8 are reporting nothing."*

---

## 7. ⚡ Tree canopy and heat: does the equity conclusion survive the resolution you chose?

**The question.** "Low-income neighborhoods have less canopy and are hotter" is a well-established finding now driving municipal tree-planting budgets. The analyses combine canopy cover, land-surface temperature, and demographics — three datasets on three different native resolutions and three different aggregation units (pixel, block group, tract).

That's a modifiable areal unit problem with money attached. **Does the ranking of which neighborhoods to plant first change with the aggregation unit and the temperature product?** If it does, cities are allocating on an artifact of a GIS default.

**Design.** One or a few cities with open data. Canopy from NLCD/high-res LiDAR-derived layers, LST from Landsat and from a higher-resolution product, demographics from ACS. Compute the canopy–heat–income relationship at pixel, block, block-group, and tract level, and across temperature products and time-of-day/season windows.

**Primary metric.** **Rank correlation of the planting priority list** across specifications, and the concrete version: **share of the planting budget that would go to different neighborhoods** depending on aggregation unit alone. Secondary: whether the sign of the equity association ever flips (it may not — and "the headline finding is robust but the priority ranking is not" is a genuinely useful, publishable result).

**Trap.** Land-surface temperature is not air temperature and is not what people experience; it correlates with impervious surface almost by construction. Be explicit that you're studying LST-based prioritization as practiced, not human heat exposure, and include a validation against any available air-temperature stations. Overclaiming here is the standard failure of this literature.

**Cost.** ⚡ Laptop. `rioxarray`, `geopandas`, ACS via `census` API.

**Deliverable.** *"The canopy–income association is robust across every specification. The priority ranking is not: only 60% of the top-20 planting neighborhoods are shared between tract-level and block-level analyses, redirecting roughly a third of the budget. Here's the aggregation choice we'd defend and why."*

---

## Picking one

**Fastest to a result:** 6 (monitoring power) — pure simulation, no data wrangling, and the output is a design table that a real monitoring program could adopt. 2 (phenology effort) is close behind.

**Highest-impact if the number comes out large:** 1 (does bias correction change the map) and 4 (PA specification curve). Both attack a claim the field acts on daily, and both are cheap.

**Most technically substantial:** 5 (bioacoustics end to end) — it's a full pipeline from raw audio through occupancy to a listing decision, which very few portfolio projects attempt, and the correlated-false-positive modeling is the hard, defensible part.

**Most GIS-flavored, if that's the direction you want:** 3 and 7.

**Continuity:** 4 and 7 are the metric-definition-audit pattern (enumerate defensible choices, measure decision spread), 2 and 6 are the dose-response/power pattern, and 1, 3, and 5 are "the field optimizes metric A but decides on B." Every one of these has a sibling in your existing docs — which means the portfolio reads as one methodological stance applied to two domains rather than a pile of unrelated repos. That's the strongest framing available to you, and it's worth writing into each README explicitly.

---

## Sources

- [A Global, Taxon-Stratified, High-Resolution Sampling-Effort Dataset From GBIF for Bias-Aware Ecological Modelling — Diversity and Distributions, 2026](https://onlinelibrary.wiley.com/doi/10.1111/ddi.70205)
- [Spatial Bias in Open Biodiversity Data: How GBIF Record Quality Shapes Conservation Analyses — MDPI](https://www.mdpi.com/2673-7159/6/2/40)
- [A quixotic view of spatial bias in modelling the distribution of species and their diversity — npj Biodiversity](https://www.nature.com/articles/s44185-023-00014-6)
- [Spatial bias in the GBIF database and its effect on modeling species' geographic distributions — Ecological Informatics](https://www.sciencedirect.com/science/article/abs/pii/S1574954113001155)
- [Consistency and Validity of Participatory Science Data: eBird vs iNaturalist — Citizen Science: Theory and Practice](https://theoryandpractice.citizenscienceassociation.org/articles/10.5334/cstp.825)
- [Vegetation Carbon Stock Estimation Using Remote Sensing: A Bibliometric and Critical Review — Forests](https://doi.org/10.3390/f17040503)
- [Multi-Source Remote Sensing and GIS for Forest Carbon Monitoring — Forests](https://www.mdpi.com/1999-4907/16/6/971)
- [Forest Carbon Diligence: Digital MRV for mapping forest structure and carbon stocks — Forest Ecology and Management](https://www.sciencedirect.com/science/article/pii/S0378112726002070)
