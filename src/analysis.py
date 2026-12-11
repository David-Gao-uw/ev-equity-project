"""Final statistical analysis for the four research questions.

This module is the runnable program for Part 3.  It reads the cleaned frames
built by :mod:`data`, runs the tests planned in the EDA, draws the figures
the report uses, and writes every number to ``notes/results.json`` so the
prose in the report cannot drift from the computation.

Run it from the repository root::

    MPLCONFIGDIR=.mplcache python src/analysis.py
"""

from __future__ import annotations

import json
import os
from typing import Dict, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from scipy import stats  # noqa: E402

import data  # noqa: E402

FIG_DIR: str = "figures"
NOTE_DIR: str = "notes"
RESULT_PATH: str = os.path.join(NOTE_DIR, "results.json")

# A permutation test with fewer shuffles cannot resolve p-values below its
# own resolution, so 10,000 is the smallest count used anywhere here.
PERMUTATIONS: int = 10000
BOOTSTRAP_REPS: int = 10000
SEED: int = 163
ALPHA: float = 0.05

BEV: str = "Battery Electric Vehicle (BEV)"
PHEV: str = "Plug-in Hybrid Electric Vehicle (PHEV)"
COLOR_LOW: str = "#c05621"
COLOR_HIGH: str = "#2b6cb0"
INK: str = "#1a202c"

# Alias so the residual helper can be annotated without a long dotted path.
OLSResults = sm.regression.linear_model.RegressionResults


# ---------------------------------------------------------------- helpers


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Return Spearman's rho without constructing a scipy result object.

    Ranking once and correlating the ranks is mathematically identical to
    ``scipy.stats.spearmanr`` but fast enough to call 10,000 times, which the
    permutation and bootstrap loops both need.
    """
    ranks_x = stats.rankdata(x)
    ranks_y = stats.rankdata(y)
    return float(np.corrcoef(ranks_x, ranks_y)[0, 1])


def region_of(zip_codes: pd.Series) -> pd.Series:
    """Return the three-digit ZIP prefix, an approximation of a region.

    Washington ZIPs group by geography in their first three digits, so
    shuffling within a prefix keeps the null distribution comparable to the
    observed data, where density varies sharply between regions.
    """
    return zip_codes.str[:3]


def stratified_permutation(
    x: np.ndarray,
    y: np.ndarray,
    regions: np.ndarray,
    reps: int = PERMUTATIONS,
    seed: int = SEED,
) -> Tuple[float, np.ndarray]:
    """Permute ``y`` within ``regions`` and return (observed rho, null rhos).

    Shuffling inside regions rather than statewide is what the EDA's
    exchangeability check called for: a statewide shuffle would mix dense
    and sparse regions and understate the spread of the null.
    """
    rng = np.random.default_rng(seed)
    observed = spearman(x, y)
    group_index = [np.where(regions == group)[0]
                   for group in np.unique(regions)]
    null = np.empty(reps, dtype=float)
    for rep in range(reps):
        shuffled = y.copy()
        for index in group_index:
            shuffled[index] = rng.permutation(shuffled[index])
        null[rep] = spearman(x, shuffled)
    return observed, null


def permutation_p(observed: float, null: np.ndarray) -> float:
    """Two-sided permutation p-value with the usual +1 correction.

    The correction keeps the p-value strictly positive, since a null of
    finite size can never prove a p-value of exactly zero.
    """
    at_least = np.sum(np.abs(null) >= abs(observed))
    return float((at_least + 1) / (len(null) + 1))


def bootstrap_rho(
    x: np.ndarray,
    y: np.ndarray,
    reps: int = BOOTSTRAP_REPS,
    seed: int = SEED,
) -> Tuple[np.ndarray, float, float]:
    """Resample ZIPs with replacement and return rhos and a 95% interval."""
    rng = np.random.default_rng(seed)
    size = len(x)
    draws = rng.integers(0, size, size=(reps, size))
    rhos = np.array([spearman(x[draw], y[draw]) for draw in draws])
    low, high = np.percentile(rhos, [2.5, 97.5])
    return rhos, float(low), float(high)


def cramers_v(chi2: float, table: np.ndarray) -> float:
    """Return Cramer's V for a contingency table."""
    total = table.sum()
    smaller = min(table.shape) - 1
    return float(np.sqrt(chi2 / (total * smaller)))


def save_figure(fig: plt.Figure, name: str) -> str:
    """Save ``fig`` into the figures directory at print resolution."""
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, name)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def style(ax: plt.Axes, title: str) -> None:
    """Apply the shared look used by every figure in this project."""
    ax.set_title(title, fontsize=11, loc="left", color=INK, pad=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(labelsize=9)


# ------------------------------------------------------------- RQ1 income


def rq1_income_gradient(pop: pd.DataFrame, income: pd.DataFrame) -> Dict:
    """Test whether EV density rises with ZIP average income.

    Returns Spearman's rho with a stratified permutation p-value and a
    bootstrap interval, plus quartile medians and the BEV share by quartile.
    """
    per_zip = data.zip_ev_counts(pop)
    merged = per_zip.merge(income, on="ZIP", how="inner")
    merged = merged[merged["RETURNS"] > 0].copy()
    merged["EV_PER_1K"] = merged["EV_COUNT"] / merged["RETURNS"] * 1000

    x = merged["AVG_AGI"].to_numpy(dtype=float)
    y = merged["EV_PER_1K"].to_numpy(dtype=float)
    regions = region_of(merged["ZIP"]).to_numpy()

    observed, null = stratified_permutation(x, y, regions)
    rhos, low, high = bootstrap_rho(x, y)
    p_value = permutation_p(observed, null)

    medians = merged.groupby("INCOME_QUARTILE")["EV_PER_1K"].median()
    mix = merged.groupby("INCOME_QUARTILE")[["BEV_COUNT", "EV_COUNT"]].sum()
    mix["PHEV_COUNT"] = mix["EV_COUNT"] - mix["BEV_COUNT"]
    table = mix[["BEV_COUNT", "PHEV_COUNT"]].to_numpy()
    chi2, chi_p, _, expected = stats.chi2_contingency(table)
    bev_share = {
        str(q): round(
            float(mix.loc[q, "BEV_COUNT"] / mix.loc[q, "EV_COUNT"]), 4
        )
        for q in mix.index
    }

    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    ax.hist(rhos, bins=60, color=COLOR_HIGH, alpha=0.85)
    for value in (low, high):
        ax.axvline(value, color=INK, linestyle="--", linewidth=1)
    ax.axvline(observed, color=COLOR_LOW, linewidth=2)
    style(ax, "Bootstrap distribution of Spearman's rho")
    ax.set_xlabel("Spearman's rho (10,000 resamples)")
    ax.set_ylabel("Resamples")
    save_figure(fig, "fig15_rq1_bootstrap.png")

    return {
        "zips": int(len(merged)),
        "spearman_rho": round(observed, 4),
        "permutation_p": p_value,
        "bootstrap_low": round(low, 4),
        "bootstrap_high": round(high, 4),
        "permutation_reps": PERMUTATIONS,
        "bootstrap_reps": BOOTSTRAP_REPS,
        "median_ev_per_1k_by_quartile": {
            str(q): round(float(v), 2) for q, v in medians.items()
        },
        "bev_share_by_quartile": bev_share,
        "bev_chi2": round(float(chi2), 2),
        "bev_p": float(chi_p),
        "bev_cramers_v": round(cramers_v(chi2, table), 4),
        "bev_min_expected": round(float(expected.min()), 1),
        "bev_test_vehicles": int(table.sum()),
        "quartile_median_income": {
            str(q): round(float(v), 1)
            for q, v in merged.groupby("INCOME_QUARTILE")["AVG_AGI"]
            .median()
            .items()
        },
    }


# ------------------------------------------------------- RQ2 used market


def rq2_secondary_market(tx: pd.DataFrame, income: pd.DataFrame) -> Dict:
    """Test whether used acquisitions reach lower-income ZIPs.

    Counts acquisitions only, because registration renewals are coded
    "Used" regardless of how the car was first bought.
    """
    counts = data.zip_condition_counts(tx, acquisitions_only=True)
    merged = counts.merge(income, on="ZIP", how="inner")
    table = (
        merged.groupby("INCOME_QUARTILE")[["New", "Used"]]
        .sum()
        .reindex([1, 2, 3, 4])
    )
    values = table.to_numpy(dtype=float)
    chi2, p_value, _, expected = stats.chi2_contingency(values)
    used_share = {
        str(q): round(float(table.loc[q, "Used"] / table.loc[q].sum()), 4)
        for q in table.index
    }

    # Robustness: one acquisition per vehicle and condition, so a car sold
    # three times cannot count three times in the same cell.
    once = (
        data.acquisitions(tx)
        .dropna(subset=["DOL Vehicle ID"])
        .drop_duplicates(subset=["DOL Vehicle ID", "New or Used Vehicle"])
    )
    once_counts = data.zip_condition_counts(once, acquisitions_only=False)
    once_merged = once_counts.merge(income, on="ZIP", how="inner")
    once_table = (
        once_merged.groupby("INCOME_QUARTILE")[["New", "Used"]]
        .sum()
        .reindex([1, 2, 3, 4])
    )
    once_values = once_table.to_numpy(dtype=float)
    once_chi2, once_p, _, _ = stats.chi2_contingency(once_values)
    once_share = {
        str(q): round(
            float(once_table.loc[q, "Used"] / once_table.loc[q].sum()), 4
        )
        for q in once_table.index
    }

    x = merged["AVG_AGI"].to_numpy(dtype=float)
    y = merged["USED_SHARE"].to_numpy(dtype=float)
    rho = spearman(x, y)

    return {
        "zips_matched": int(len(merged)),
        "acquisitions": int(table.to_numpy().sum()),
        "used_share_by_quartile": used_share,
        "chi2": round(float(chi2), 2),
        "p_value": float(p_value),
        "cramers_v": round(cramers_v(chi2, values), 4),
        "min_expected": round(float(expected.min()), 1),
        "used_share_rho_vs_income": round(rho, 4),
        "robust_once_per_vehicle": {
            "used_share_by_quartile": once_share,
            "chi2": round(float(once_chi2), 2),
            "p_value": float(once_p),
            "cramers_v": round(cramers_v(once_chi2, once_values), 4),
        },
    }


# ----------------------------------------------------- RQ3 county spread


def rq3_county_diffusion(tx: pd.DataFrame) -> Dict:
    """Describe how new EV titles spread across counties over time."""
    table = data.new_titles_by_county(tx)
    # 2026 is a partial year in this snapshot, so growth rates start at 2012
    # and end at the last complete year.
    complete = table.loc[table.index <= 2025]
    totals = complete.sum(axis=1)
    king_share = {}
    for year in complete.index:
        if totals.loc[year] > 0:
            king_share[str(int(year))] = round(
                float(complete.loc[year, "King"] / totals.loc[year]), 4
            )
    counties = complete.sum(axis=0).sort_values(ascending=False)
    growth = {}
    for year in [year for year in totals.index if year >= 2012]:
        if totals.loc[year - 1] > 0:
            growth[str(int(year))] = round(
                float(totals.loc[year] / totals.loc[year - 1] - 1), 4
            )
    trailing = {}
    for year in totals.index:
        window = totals.loc[year - 2: year]
        if len(window) == 3:
            trailing[str(int(year))] = round(float(window.mean()), 1)
    return {
        "years": [int(year) for year in complete.index],
        "counties_with_titles": int((counties > 0).sum()),
        "top_counties": {
            str(name): int(value) for name, value in counties.head(8).items()
        },
        "king_share_by_year": king_share,
        "statewide_totals": {
            str(int(year)): int(value) for year, value in totals.items()
        },
        "year_over_year_growth": growth,
        "trailing_three_year_mean": trailing,
    }


# ----------------------------------------------------- RQ4 policy cutoff


def _latest_sale_per_vehicle(sales: pd.DataFrame) -> pd.DataFrame:
    """Keep each vehicle's most recent priced sale.

    A vehicle sold twice would otherwise be counted twice, which violates
    the independence assumption of both tests used for RQ4.
    """
    ordered = sales.sort_values("TX_ORDER")
    return ordered.drop_duplicates(subset=["DOL Vehicle ID"], keep="last")


def rq4_policy_threshold(tx: pd.DataFrame, pop: pd.DataFrame) -> Dict:
    """Test whether the 30-mile HB 2042 threshold shows up in used prices."""
    dated = data.add_date_columns(tx)
    sales = data.used_sales(dated)
    latest = _latest_sale_per_vehicle(sales)

    below = latest.loc[
        ~latest["ABOVE_THRESHOLD"], "Sale Price"
    ].to_numpy(float)
    above = latest.loc[
        latest["ABOVE_THRESHOLD"], "Sale Price"
    ].to_numpy(float)

    u_stat, u_p = stats.mannwhitneyu(below, above, alternative="two-sided")
    # Rank-biserial correlation is the effect size that pairs with U.
    rank_effect = 1 - (2 * float(u_stat)) / (len(below) * len(above))

    model_frame = latest.rename(
        columns={
            "Sale Price": "price",
            "Electric Range": "ev_range",
            "Model Year": "model_year",
            "Odometer Reading": "odometer",
        }
    ).copy()
    model_frame["log_price"] = np.log(model_frame["price"])
    model_frame["above"] = model_frame["ABOVE_THRESHOLD"].astype(int)
    usable = model_frame[
        model_frame["odometer"].between(1, 500000)
    ].dropna(subset=["log_price", "ev_range", "model_year", "odometer"]).copy()
    # Centring at 30 miles makes the threshold term a discontinuity at the
    # policy line rather than a difference extrapolated back to range zero.
    usable["range_c"] = usable["ev_range"] - data.HB2042_RANGE_MILES

    design = pd.DataFrame(
        {
            "const": 1.0,
            "range_c": usable["range_c"].astype(float),
            "above": usable["above"].astype(float),
            "model_year": usable["model_year"].astype(float),
            "odometer": usable["odometer"].astype(float),
        }
    )
    design["range_x_above"] = design["range_c"] * design["above"]
    model = sm.OLS(
        usable["log_price"].astype(float), design
    ).fit(cov_type="HC3")

    interaction = float(model.params["range_x_above"])
    interaction_p = float(model.pvalues["range_x_above"])
    low, high = model.conf_int().loc["range_x_above"]
    # On the log scale a coefficient of b means prices change by e^b - 1.
    per_mile_pct = float((np.exp(interaction) - 1) * 100)
    jump = float(model.params["above"])
    jump_pct = float((np.exp(jump) - 1) * 100)
    # The report quotes these on the percent scale, so convert them here
    # rather than by hand: e^b - 1 is not symmetric around the estimate.
    jump_low, jump_high = model.conf_int().loc["above"]
    slope_above = float(model.params["range_c"] + interaction)
    odometer_10k = float(model.params["odometer"]) * 10000

    # Local robustness check: inside a narrow band around the cutoff the
    # two groups come from similar model generations, so a raw comparison is
    # less confounded than the full-sample one.
    narrow = latest[
        latest["Electric Range"].between(25, 34, inclusive="both")
    ]
    win_low = narrow.loc[narrow["Electric Range"] < 30, "Sale Price"]
    win_high = narrow.loc[narrow["Electric Range"] >= 30, "Sale Price"]
    win_u, win_p = stats.mannwhitneyu(
        win_low.to_numpy(float), win_high.to_numpy(float),
        alternative="two-sided",
    )

    residuals = model.resid
    breusch = _breusch_pagan(model)

    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    sample = usable.sample(n=min(4000, len(usable)), random_state=SEED)
    ax.scatter(sample["ev_range"], sample["log_price"], s=4, alpha=0.15,
               color="#718096", label="Used sales (4,000 shown)")
    cutoff = data.HB2042_RANGE_MILES
    # Draw each segment only over its own side of the cutoff: extending the
    # below-30 slope to 337 miles would plot a prediction with no data.
    for side, colour, label, grid in (
        (0, COLOR_LOW, "Below 30 miles", np.linspace(1, cutoff, 50)),
        (1, COLOR_HIGH, "30 miles or more", np.linspace(cutoff, 337, 200)),
    ):
        centred = grid - cutoff
        frame = pd.DataFrame({"const": 1.0, "range_c": centred,
                              "above": float(side),
                              "model_year": float(usable["model_year"].mean()),
                              "odometer": float(usable["odometer"].mean())})
        frame["range_x_above"] = frame["range_c"] * frame["above"]
        fitted = model.predict(frame)
        ax.plot(grid, fitted, color=colour, linewidth=2, label=label)
    ax.axvline(data.HB2042_RANGE_MILES, color=INK, linestyle="--",
               linewidth=1)
    style(ax, "Fitted log price against range, either side of the cutoff")
    ax.set_xlabel("Electric range (miles)")
    ax.set_ylabel("log sale price")
    ax.legend(fontsize=8, frameon=False)
    save_figure(fig, "fig16_rq4_segmented_fit.png")

    terms = [
        ("range_c", "Range per mile, below 30"),
        ("range_x_above", "Extra slope per mile (30+)"),
        ("above", "Jump at exactly 30 miles"),
        ("model_year", "Model year"),
        ("odometer", "Odometer (per mile)"),
    ]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    positions = list(range(len(terms)))
    for position, (term, label) in zip(positions, terms):
        estimate = float(model.params[term])
        error = float(model.bse[term])
        ax.errorbar(estimate, position, xerr=1.96 * error, fmt="o",
                    color=COLOR_HIGH if term != "range_x_above" else COLOR_LOW,
                    markersize=6, capsize=3)
    ax.axvline(0, color=INK, linewidth=1)
    ax.set_yticks(positions)
    ax.set_yticklabels([label for _, label in terms])
    ax.invert_yaxis()
    style(ax, "OLS coefficients with 95% intervals (HC3 errors)")
    ax.set_xlabel("Coefficient on log price")
    save_figure(fig, "fig17_rq4_coefficients.png")

    ols_terms: Dict[str, Dict] = {}
    for term in design.columns:
        if term == "const":
            continue
        term_low, term_high = model.conf_int().loc[term]
        ols_terms[term] = {
            "coef": round(float(model.params[term]), 6),
            "se": round(float(model.bse[term]), 6),
            "p": float(model.pvalues[term]),
            "ci": [round(float(term_low), 6), round(float(term_high), 6)],
        }

    return {
        "sales_in_band": int(len(sales)),
        "ols_terms": ols_terms,
        "sales_one_per_vehicle": int(len(latest)),
        "below_30": int(len(below)),
        "above_30": int(len(above)),
        "median_price_below": float(np.median(below)),
        "median_price_above": float(np.median(above)),
        "mann_whitney_u": float(u_stat),
        "mann_whitney_p": float(u_p),
        "rank_biserial": round(float(rank_effect), 4),
        "ols_rows": int(len(usable)),
        "interaction_coef": round(interaction, 6),
        "interaction_p": interaction_p,
        "interaction_ci": [round(float(low), 6), round(float(high), 6)],
        "interaction_pct_per_mile": round(per_mile_pct, 4),
        "jump_at_30_log": round(jump, 6),
        "jump_at_30_pct": round(jump_pct, 3),
        "jump_at_30_pct_ci": [
            round(float((np.exp(jump_low) - 1) * 100), 3),
            round(float((np.exp(jump_high) - 1) * 100), 3),
        ],
        "interaction_pct_ci": [
            round(float((np.exp(low) - 1) * 100), 3),
            round(float((np.exp(high) - 1) * 100), 3),
        ],
        "slope_above_pct_per_mile": round(
            float((np.exp(slope_above) - 1) * 100), 3
        ),
        "model_year_pct": round(
            float((np.exp(model.params["model_year"]) - 1) * 100), 3
        ),
        "odometer_pct_per_10k_miles": round(
            float((np.exp(odometer_10k) - 1) * 100), 3
        ),
        "slope_below_pct_per_mile": round(
            float((np.exp(model.params["range_c"]) - 1) * 100), 3
        ),
        "r_squared": round(float(model.rsquared), 4),
        "residual_skew": round(float(stats.skew(residuals)), 4),
        "breusch_pagan_p": breusch,
        "local_window": {
            "miles_25_29": int(len(win_low)),
            "miles_30_34": int(len(win_high)),
            "median_25_29": float(win_low.median()),
            "median_30_34": float(win_high.median()),
            "p_value": float(win_p),
        },
    }


def _breusch_pagan(model: OLSResults) -> float:
    """Return the Breusch-Pagan p-value for a fitted OLS model."""
    from statsmodels.stats.diagnostic import het_breuschpagan

    statistic, p_value, _, _ = het_breuschpagan(
        model.resid, model.model.exog
    )
    return float(p_value)


# ------------------------------------------------------------------- main


def main() -> None:
    """Run all four analyses, write figures and a JSON of every number."""
    os.makedirs(NOTE_DIR, exist_ok=True)

    pop = data.load_ev_population()
    tx = data.load_ev_transactions()
    income = data.add_income_quartile(
        data.income_profile(data.load_irs_zip_income())
    )

    results: Dict[str, Dict] = {
        "rq1": rq1_income_gradient(pop, income),
        "rq2": rq2_secondary_market(tx, income),
        "rq3": rq3_county_diffusion(tx),
        "rq4": rq4_policy_threshold(tx, pop),
        "sample": {
            "population_rows": int(len(pop)),
            "transaction_rows": int(len(tx)),
            "income_zips": int(len(income)),
        },
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)

    for key in ("rq1", "rq2", "rq3", "rq4"):
        print(f"{key}: {json.dumps(results[key])[:300]}")
    print(f"\nResults written to {RESULT_PATH}")


if __name__ == "__main__":
    main()
