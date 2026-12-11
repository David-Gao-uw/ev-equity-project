---
title: "Electrification and Equity: Who Receives Washington's Electric Vehicle Subsidy"
subtitle: "CSE 163 Final Project — Part 3: Report"
---

**Author:** David Gao  **Course:** CSE 163, Autumn 2026

**GitHub repository:** <https://github.com/David-Gao-uw/ev-equity-project>

## 2. Summary of Questions and Results

1. **Is EV ownership across Washington ZIP codes associated with average income, and how large is the gradient?** Yes, strongly: Spearman's ρ = 0.775 (95% bootstrap interval 0.72–0.82), and the median ZIP moves from 27 to 144 EVs per 1,000 tax returns between the poorest and richest quartiles — a 5.3× spread.
2. **Do used EVs reach lower-income ZIP codes than new ones?** Yes. Among changes of ownership, used cars are 46.2% of acquisitions in the poorest quartile and 30.7% in the richest, a gradient that is visible only once registration renewals are excluded from the count.
3. **Is EV adoption spreading beyond King County?** Yes. King County's share of new EV titles fell from 64% in 2016 to 51% in 2025, and every one of the 39 counties now records new titles; statewide new titles fell 8.0% in 2025, the first decline since 2019.
4. **Does the 30-mile HB 2042 range threshold appear in used-EV prices?** Yes, but the effect is small. After controlling for model year and odometer, a used EV just above 30 miles sells for about 4.7% more than the trend through shorter-range cars predicts (95% CI 2.9%–6.5%, p ≈ 1 × 10⁻⁷), and each additional mile of range is worth 4.2 percentage points more above the threshold than below it.

## 3. Motivation

Washington forgoes revenue each year through EV tax exemptions, and a tax expenditure is a distributive choice: it matters who receives it. The exemptions are capped by vehicle price, which steers the benefit toward buyers of more expensive cars, while the practical prerequisites for owning an EV — off-street parking, a charger, home ownership — are themselves unevenly distributed. Whether the subsidy is therefore regressive is an empirical question, answerable from registration and income records without any modelling assumptions.

The question also has a forward-looking half. A subsidy's equity profile today is a snapshot of the new-car market; electrification over time depends on whether those cars eventually reach households that could not buy them new. If the used market steadily moves EVs from high-income to lower-income ZIP codes, then the regressive shape of the purchase incentive is a starting point rather than a permanent feature. Measuring *where* adoption lands, and *through which market channel*, is what makes incentive design possible — and it requires the join of registration, transaction, and income data that this project performs.

## 4. Datasets

Three public datasets, each a direct CSV download requiring no account or API key. Sizes describe the snapshot downloaded on 18 November 2026; the DOL files refresh monthly, and `src/download.py` records this snapshot's size and row count so a later download that differs is flagged rather than silently analysed.

| Dataset | Rows × columns (used) | What one row represents |
|---|---|---|
| **D1** WA DOL, Electric Vehicle Population | 304,258 × 16 (11 used) | one currently registered electric vehicle |
| **D2** WA DOL, EV Title and Registration Activity | 1,964,093 × 33 (13 used) | one title or registration event |
| **D3** IRS Statistics of Income, ZIP Code Data (TY2022) | 166,131 × 165 (6 used) | one ZIP code × AGI bracket |

- D1: <https://data.wa.gov/api/views/f6w7-q2d2/rows.csv?accessType=DOWNLOAD>
- D2: <https://data.wa.gov/api/views/rpr4-cgyd/rows.csv?accessType=DOWNLOAD>
- D3: <https://www.irs.gov/pub/irs-soi/22zpallagi.csv>

| Dataset | Columns analysed and why | Left out |
|---|---|---|
| **D1** | `Postal Code` and `ZIP` (join to income), `Electric Vehicle Type` (BEV/PHEV mix), `Electric Range` (RQ4 range labels), `Model Year`, `DOL Vehicle ID` (join to D2), `County`, `Electric Utility` | `VIN (1-10)`, `Legislative District`, `Vehicle Location`, `City`, `Make`, `Model` |
| **D2** | `Postal Code` (join to income), `Transaction Type` (renewal vs acquisition), `New or Used Vehicle` (RQ2, RQ4), `Sale Price`, `Electric Range`, `Model Year`, `Odometer Reading` (RQ4 model), `Transaction Date`, `Year`, `County` (RQ3), `DOL Vehicle ID` (join to D1) | the seven HB 2042 eligibility flag columns, fee columns, `Sale Date`, `Primary Use`, `Make`, `Model`, `City`, `2020 GEOID` |
| **D3** | `zipcode` (join key), `STATE` (filter to WA), `agi_stub`, `N1` (returns), `A00100` (total AGI), plus the derived `AVG_AGI` | the other 159 income and deduction columns |

: Table 1. Columns used from each dataset and the reason each is needed.

All cleaning is programmatic, in `src/data.py`. No CSV is edited by hand, and no row is imputed: every exclusion is a documented, tested rule.

## 5. Method

**Preparation.** `src/data.py` loads each file with an explicit column list, reads `Postal Code` as text so leading zeros survive, and normalises ZIPs to five digits. Anything that is not a real ZIP — including the IRS pseudo-codes `00000` (state total) and `99999` (suppressed small ZIPs) — becomes `NA`, so no join can ever match on it. Vehicles are deduplicated on `DOL Vehicle ID`; `VIN (1-10)` is a ten-character prefix shared across different vehicles and cannot serve as a key. `src/eda_report.py` profiles the EDA; `src/analysis.py` runs the four analyses below and writes every number to `notes/results.json`.

**Measures.** *EV density* is EVs per 1,000 tax returns in a ZIP, not per resident: the IRS returns count is the only population denominator that arrives with the income data, and it keeps numerator and denominator from different vintages out of the ratio. *Income* is total AGI divided by returns within a ZIP, weighted so that each income quartile holds a comparable number of filers rather than a comparable number of ZIPs. *Acquisition* means a title event (original title or transfer), excluding the 49.1% of D2 rows that are registration renewals.

**Tests.** RQ1: Spearman's ρ with a permutation p-value (10,000 shuffles stratified by three-digit ZIP region) and a percentile bootstrap interval (10,000 resamples). RQ2: chi-square test of independence with Cramér's V, repeated on one acquisition per vehicle as a robustness check. RQ3: descriptive — annual new-title counts, year-over-year growth, three-year trailing mean, and King County's share. RQ4: Mann-Whitney U on prices either side of the threshold, and OLS on log price with range centred at 30 miles, an above/below term, their interaction, model year, and odometer, using HC3 robust errors.

## 6. EDA Highlights

The EDA's job was to find the coding conventions that would have produced plausible but wrong answers. Four mattered.

1. **Renewals are coded "Used".** Nearly half of D2's rows are registration renewals, and every one is labelled used regardless of how the car was bought. Counting all events makes the used share look flat across income (84.7%, 84.6%, 84.7%, 83.2%; V = 0.021) and hides the gradient RQ2 actually measures.
2. **Range 0 means "not researched".** D1 labels exactly its 200,807 zero-range vehicles that way, and D2 flags all 932,319 zero-range rows as meeting the 30-mile rule. A zero is missing data, not a short-range car; RQ4 drops these rows.
3. **IRS pseudo-ZIPs.** The first pass treated `99999` as the state's largest ZIP with 51,180 returns; it is a suppression code covering many small ZIPs at once.
4. **Typed dates as prices.** Three "sale prices" of 12,312,016, 11,292,025 and 11,032,022 dollars are the dates 12/31/2016, 11/29/2025 and 11/03/2022 typed into a price field. Prices are restricted to \$1,000–\$250,000.

The EDA also established that the joins are sound: measured by rows, D1 × D3 covers 99.5% of vehicles, D2 × D3 covers 99.5% of acquisitions, and every D1 vehicle appears in D2. The unmatched ZIPs are small rural codes suppressed in the IRS file, which is why coverage is reported by rows rather than by ZIP.

| Join | Key coverage | Row coverage |
|---|---|---|
| D1 × D3 (RQ1) | 491 of 1,198 ZIPs (41.0%) | 99.5% of EV rows |
| D2 × D3 (RQ2) | 495 of 1,297 ZIPs (38.2%) | 99.5% of acquisitions |
| D2 × D1 (RQ4) | every D1 vehicle appears in D2 | 100% of D1, 74.6% of D2's 407,930 vehicle IDs |

: Table 2. Join coverage, measured by rows rather than by keys.

## 7. Results

### 7.1 RQ1 — EV density tracks income closely

Across 491 matched ZIPs, Spearman's ρ between average AGI per return and EVs per 1,000 returns is **0.775**, with a permutation p-value below 10⁻⁴ (the resolution limit of 10,000 shuffles) and a bootstrap interval of **0.72 to 0.82**. The association also holds *within* geography: computing ρ separately inside each of the 13 three-digit ZIP regions returns a positive value in all 13, from 0.362 (region 981) to 0.894 (region 989). The statewide coefficient is therefore not an artefact of comparing dense Seattle ZIPs against sparse rural ones.

The gradient is not driven by one place: dropping ZIP 98134, an industrial district holding 1,126 EVs against 360 returns (almost certainly fleet registrations), moves ρ only to 0.774.

| | Q1 (lowest) | Q2 | Q3 | Q4 (highest) |
|---|---|---|---|---|
| Median income per return | \$65.3k | \$82.9k | \$103.8k | \$165.7k |
| Median EVs per 1,000 returns | 27.3 | 50.2 | 84.6 | 143.7 |
| BEV share of EVs | 75.6% | 78.1% | 79.9% | 83.2% |

: Table 3. EV density and powertrain mix by income quartile (n = 491 ZIPs).

Figure 1 shows the relationship and Figure 2 the quartile medians. The 5.3× spread across quartiles is the quantitative core of the equity claim: EV ownership in Washington is not merely correlated with income, it is organised by it.

![Figure 1. EV density rises with ZIP income across four orders of magnitude.](figures/fig09_ev_density_vs_income.png)

![Figure 2. The median top-quartile ZIP has 5.3 times the EV density of the bottom quartile.](figures/fig10_ev_density_by_quartile.png)

Income predicts *how many* EVs a ZIP has far better than *which kind*: the BEV share rises only 7.6 points across the full income range (χ² = 1,382, n = 302,726, V = 0.068, p ≈ 3 × 10⁻²⁹⁹). Plug-in hybrids and battery-electric cars are distributed across the income range; the concentration is in the volume of adoption.

Figure 3 shows the bootstrap distribution. Its width is the honest precision of the estimate: even at the interval's lower bound, the gradient is strong.

![Figure 3. The bootstrap interval for ρ excludes any weak-gradient explanation.](figures/fig15_rq1_bootstrap.png)

### 7.2 RQ2 — used EVs do reach lower-income ZIPs

Among 495,739 acquisitions in 495 matched ZIPs, the used share falls monotonically with income: **46.2% → 42.4% → 39.8% → 30.7%** from the poorest to the richest quartile (Figure 4; χ² = 7,518.9, p < 10⁻³⁰⁰, Cramér's V = 0.123; minimum expected cell 21,238). Across ZIPs rather than quartiles, the correlation between income and used share is ρ = −0.538.

The result survives the obvious objection that popular models are sold several times: restricting to one acquisition per vehicle and condition gives 39.3% → 36.3% → 34.4% → 27.0% with V = 0.102, the same direction and a slightly smaller magnitude.

![Figure 4. Counting acquisitions, used cars are 46% of Q1 but 31% of Q4.](figures/fig11_used_share_by_quartile.png)

![Figure 5. Q4 has four times Q1's acquisitions, and most of Q4's are new cars.](figures/fig12_acquisitions_by_quartile.png)

The implication is that the secondary market is not neutral. A subsidy whose benefit concentrates in high-income new-car purchases is partly recovered later: the cheapest EVs entering low-income ZIPs are overwhelmingly cars someone else bought new. This is the most policy-relevant finding in the project, because it suggests the tax expenditure buys two things at once — new-car adoption now, and a supply of affordable used EVs later.

The effect is real but moderate: V = 0.123 is a small-to-medium association, so income explains the used share only partly, and the richest quartile still records 71,000 used acquisitions — 2.7 times the poorest quartile's count, because its total volume is four times larger (Figure 5).

### 7.3 RQ3 — adoption is spreading, and it just contracted

King County's share of new EV titles fell from **64% in 2016 to 51% in 2025** (Figure 6), with all 39 Washington counties recording new titles by the end of the period. The trailing three-year mean of statewide new titles rose every year to 54,199 in 2025.

| County | New EV titles, 2010–2025 | Share of state total |
|---|---|---|
| King | 152,897 | 54.7% |
| Snohomish | 33,650 | 12.0% |
| Pierce | 22,543 | 8.1% |
| Clark | 15,427 | 5.5% |
| Thurston | 9,025 | 3.2% |
| All other 34 counties | 45,849 | 16.4% |
| **State total** | **279,391** | **100%** |

: Table 4. Cumulative new EV titles by county, 2010–2025.

Then growth stalled: statewide new titles fell **8.0% in 2025** (4,598 fewer titles), after growth of 70.6% in 2023 and 11.1% in 2024. The series has dipped before, in 2015 (−10.4%) and 2019 (−6.2%), but those were falls of 485 and 789 titles; 2025 is the first decline since 2019 and by far the largest in absolute terms. Two readings are consistent with the data. The diffusion reading is that adoption has moved past the early-adopter counties and growth is now limited by the size of the remaining market. The policy reading is that the federal clean-vehicle credit, which buyers could claim at the point of sale, ended in autumn 2025, removing a large and highly visible discount. This project can separate neither, because it holds no data on incentives or household decisions — a limitation returned to in §8.

![Figure 6. King County's share of new EV titles fell from 64% in 2016 to 51% in 2025.](figures/fig06_king_share_new_titles.png)

### 7.4 RQ4 — the policy threshold is visible but small

The RQ4 sample is 92,726 used sales priced between \$1,000 and \$250,000 with a researched range; the tests use one sale per vehicle (72,825 sales: 17,051 below 30 miles, 55,774 at or above).

The raw comparison is counter-intuitive: median price is **\$27,990 below 30 miles and \$20,998 above** (Mann-Whitney U = 5.64 × 10⁸, p ≈ 4 × 10⁻²⁹⁶, rank-biserial −0.186). Read naively this says long-range used EVs are cheaper. They are not cheaper *because* they have range; the below-30 group is dominated by recent plug-in hybrids (a 2022 RAV4 Prime has 42 miles of electric range and a high price), while the above-30 group carries a decade of early short-range battery cars. Range and vehicle generation are entangled.

Figure 7 makes the entanglement visible: median price climbs from \$13,400 in the 1–9-mile bin to \$28,995 at 20–29 miles, collapses below \$11,000 in the 60–89-mile bins where early Leafs sit, and recovers above 200 miles. Price is not monotone in range, which is exactly why a level comparison cannot answer RQ4.

![Figure 7. Price is not monotone in range: 40–49-mile cars fetch a median \$42,026, 60–89-mile cars under \$11,000.](figures/fig14_price_by_range.png)

The regression therefore asks a *local* question: after controlling for model year and odometer, is there a discontinuity at the policy line? The answer is yes, and it is small.

| Term | Coefficient (log price) | Interpretation |
|---|---|---|
| Range, per mile below 30 | −0.0387 | −3.8% per mile |
| Range, extra per mile at 30+ | +0.0411 | +4.2 percentage points per mile |
| Level shift at 30 miles | +0.0459 | **+4.7%**, 95% CI [2.9%, 6.5%], p ≈ 1 × 10⁻⁷ |
| Model year | +0.1242 | +13.2% per year newer |
| Odometer, per mile | −0.000007 | −6.7% per 10,000 miles |

: Table 5. OLS on log sale price, HC3 errors, n = 72,674, R² = 0.510.

![Figure 8. Fitted log price either side of the cutoff, holding year and odometer at their means.](figures/fig16_rq4_segmented_fit.png)

Two things follow. First, the threshold has a detectable signature: a used EV just above 30 miles sells about 4.7% above the trend implied by shorter-range cars of the same age and mileage (Figure 8). That is consistent with an eligibility premium, since 30 miles of range is one of the conditions for a used EV to qualify for Washington's exemption. Whether 4.7% is large or small relative to the exemption cannot be judged here, because the exemption's value depends on price caps and local tax rates that this data does not hold (§8). Second, the slope flips: below 30 miles each extra mile *lowers* price by 3.8%, while above 30 miles each mile *raises* it by 0.2%. The negative slope below the line holds year and odometer fixed, so it most likely reflects which makes and models sit in that band, which the model cannot see (§8). The interaction (+4.2 points per mile, 95% CI [4.0, 4.4]; Figure 9) is the statistical statement of that break.

![Figure 9. Coefficients with 95% intervals; the threshold jump is small but clearly above zero.](figures/fig17_rq4_coefficients.png)

A raw comparison inside a narrow window makes the same point more sharply. Restricting to cars listed at 25–29 miles versus 30–34 miles — where model generations are closer than in the full sample — the median price jumps from **\$26,998 to \$34,776**, a raw gap of +29% that is far larger than the model's +4.7% discontinuity. The difference is composition: once model year and odometer are held fixed, most of the gap disappears, so an unadjusted comparison overstates the threshold's association with price roughly sixfold. That gap is the reason RQ4 reports a regression rather than a difference in medians. The adjusted figure (2.9%–6.5%) is the defensible one; the raw 29% is an upper bound that mixes the threshold with vehicle age and wear.

![Figure 10. Every zero range in D2 is labelled "not researched" in D1 — never a short range.](figures/fig13_range_vs_d1_label.png)

Figure 10 is the evidence behind the zero-range rule. It cross-tabulates each D2 range group against D1's eligibility label: the grey share is vehicles that have left the fleet, and the zero group is uniformly labelled "range not researched". Treating those 932,319 rows as short-range cars would have put them in the below-30 group and corrupted both RQ4 tests.

Model diagnostics support the specification: residuals are close to symmetric (skew −0.43) and R² is 0.51, but Breusch-Pagan rejects constant variance (p < 0.001), which is why the reported errors are HC3 rather than classical. The point estimates are unaffected; only classical intervals would have been wrong, because they assume constant variance.

## 8. Impact and Limitations

**Who benefits from this analysis.** State agencies that design EV incentives gain a measured picture of where the benefit lands: adoption is concentrated 5.3× in the richest quartile, and the used market is the mechanism by which cars later reach poorer ZIPs. Municipal and utility planners can read the same numbers as a charging-infrastructure priority map. The result that matters most for policy is the combination: a purchase subsidy that looks regressive in year one is partly a supply program for the used market in year ten.

**Who is excluded — and by the data, not just by policy.** Three exclusions are structural. First, ZIP-level income is built from *tax filers*; households that do not file are absent, and they are disproportionately low-income, so the measured income gradient is if anything understated at the bottom. Second, the IRS folds ZIPs too small to disclose into the `99999` code, which this analysis must drop, and that removes exactly the small rural ZIPs where charging access is worst. Third, D1 records the address of registration, not of use: fleet vehicles registered to a business address (ZIP 98134's 1,126 EVs against 360 returns) inflate urban density and do not represent household adoption.

**Biases that could change the conclusions.** (i) *Survivor bias.* D1 is the current fleet; vehicles that were scrapped or exported are gone, so early-adoption failure is invisible. (ii) *Price missingness.* Only 9.1% of used transactions record a positive sale price, and the 92,726 usable sales are not a random sample of used sales — gift transfers and family sales, which likely favour lower-income buyers, are exactly the ones recorded at \$0. (iii) *Ecological inference.* Every result is about ZIP codes, not people; a ZIP with high average income contains low-income households, and nothing here licenses an individual-level claim. (iv) *Omitted vehicle identity.* The RQ4 model controls model year and odometer but not make and model, so part of the measured threshold jump could be a composition difference between the two sides.

**What this analysis must not be used for.** It cannot estimate the causal effect of the tax exemption on adoption, because Washington's EV buyers differ from non-buyers in ways this data does not observe. It cannot price the subsidy's incidence, because the exemption's value depends on vehicle price and buyer tax liability, neither of which is here. And the 2025 decline in new titles should not be attributed to the federal credit ending — the timing is suggestive, but this project cannot separate a policy effect from a market slowdown or a data-lag artifact.

**What would strengthen it.** Tract-level income rather than ZIP, model fixed effects in the RQ4 regression, and a comparison state without a purchase incentive would each close one of the gaps above. None requires new data sources beyond what is public.

## 9. Challenge Goals

**Multiple Datasets.** Met, and stronger than planned. Three datasets are combined in three joins: D1 × D3 for RQ1 (99.5% of EV rows matched), D2 × D3 for RQ2 (99.5% of acquisitions), and D2 × D1 for RQ4, where the join is what identifies "range not researched" — without D1's label, the 932,319 zero-range rows would look like short-range cars and RQ4 would be wrong. Before every merge the code asserts the join key is unique on the "one" side, so no merge can silently duplicate rows.

**Result Validity.** Met. Four tests are reported with their assumptions checked against the data rather than asserted: Spearman's ρ with a *stratified* permutation (a statewide shuffle misstates the null because the share of ZIPs above the statewide median density ranges from 2% to 97% across regions), a bootstrap interval, a chi-square with Cramér's V and a one-per-vehicle robustness run, and for RQ4 both a rank test chosen because price is skewed (skewness 1.75 after the price rule) and an OLS with HC3 errors chosen because Breusch-Pagan rejects constant variance. The EDA changed two of these designs — the stratification and the log/robust specification — which is what assumption checking is for.

No goal was scaled back. The initial EDA draft reported a flat used share; the audit that found the renewal coding turned that into the project's strongest result, so the work grew rather than shrank.

## 10. Work Plan Evaluation

Tasks 1–2 (downloaders, loaders, cleaning) were budgeted at 10 hours and took about 1.5, because at most 0.004% of cells are missing in any file and no imputation was needed. Task 3 (EDA) was budgeted at 4 hours and its first pass took 2.5 — but the estimate was wrong in a way worth recording: the effort did not go into missing values, it went into *coding conventions*. Renewals coded as used, zero meaning unresearched, IRS pseudo-ZIPs, and dates typed into price fields each required an audit pass against the raw files, and each changed a research question's measurement.

Tasks 4–6 (tests, models, report) were estimated at 20 hours. The reality is close to that, with one addition: a type-annotation pass over all modules after TA feedback, which also served as a second review of every signature. The planned decision log `notes/eda.md` became §6 and `notes/results.json`. The project ran on Python 3.9.6 rather than the planned 3.11; every pinned package supports it.

## 11. Testing

The dangerous failures here are silent. A join that matches the wrong rows, or a count that includes renewals, still runs and still draws a plausible figure. So every test asserts an exact value, and the suite is 41 tests across three files, all run with `pytest tests/`.

- **Unit tests** (38, in `tests/test_data.py`, `tests/test_eda_report.py`, `tests/test_analysis.py`) use hand-built frames with known answers: ZIP normalisation (leading zeros, `00000`, `99999`, float input), duplicate-vehicle detection, weighted quartiles, date parsing, exclusion of renewals, every RQ4 rule (29/30 miles, typed dates, zero range), the seven-number summary, Cramér's V on a table with χ² = 20 by hand, Spearman against `scipy`, permutation p-value bounds, bootstrap interval ordering, and the one-sale-per-vehicle rule.
- **Independent cross-check** (3, in `tests/test_cross_check.py`): the per-ZIP aggregates of all three files are recounted with Python's `csv` module and plain dictionaries instead of pandas, and must match exactly; the RQ1 quartile medians and RQ2 used shares are rebuilt from those raw counts and compared with the JSON the analysis writes.
- **Guards**: a renamed upstream column raises `KeyError` via explicit `usecols`, a duplicated vehicle raises, and a duplicated join key raises before any merge. Every figure was inspected visually, `flake8` passes on all source and test files, and all modules carry type annotations.

The tests were checked against real failures. The audit of the first draft found a pseudo-ZIP counted as a place, renewals counted as acquisitions, and a helper that split missing values under two labels; each now has a test that fails on the old behaviour.

## 12. Citations and Collaboration

Data: Washington State Department of Licensing open data (field definitions for both EV files); Internal Revenue Service Statistics of Income, ZIP Code Data documentation (`A00100`, `agi_stub`, and the `99999` suppression code). Software: `pandas`, `numpy`, `scipy`, `statsmodels`, `matplotlib` reference documentation.

I consulted no people outside the course staff. I used an AI coding assistant to scaffold the loader modules, to audit the code and report against the raw data, and to help edit prose in this report. All analysis decisions, interpretations, and the accuracy of every reported number are my responsibility, and every number is reproducible from the repository by following the README.
