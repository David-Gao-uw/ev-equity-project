"""Tests for src/analysis.py.

These tests pin the behaviour of the statistical helpers on inputs whose
answers are known by construction, so a change in the permutation, bootstrap
or effect-size code cannot pass unnoticed.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import analysis  # noqa: E402


def test_spearman_matches_scipy() -> None:
    rng = np.random.default_rng(0)
    x = rng.normal(size=80)
    y = 0.6 * x + rng.normal(size=80)
    expected, _ = stats.spearmanr(x, y)
    assert analysis.spearman(x, y) == pytest.approx(expected)


def test_spearman_is_monotone_invariant() -> None:
    x = np.arange(1, 21, dtype=float)
    y = np.exp(x / 3)
    assert analysis.spearman(x, y) == pytest.approx(1.0)


def test_permutation_p_cannot_be_zero() -> None:
    null = np.array([0.1, 0.2, 0.3])
    # an observed value beyond every shuffles still returns a positive p
    assert analysis.permutation_p(9.9, null) == pytest.approx(1 / 4)


def test_permutation_p_counts_two_sided() -> None:
    null = np.array([-0.5, -0.1, 0.1, 0.5])
    # |observed| == 0.5 is matched by two entries, plus the +1 correction
    assert analysis.permutation_p(0.5, null) == pytest.approx(3 / 5)


def test_stratified_permutation_returns_observed_and_nulls() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(size=40)
    y = 2 * x + rng.normal(size=40)
    regions = np.array(["980"] * 20 + ["981"] * 20)
    observed, null = analysis.stratified_permutation(
        x, y, regions, reps=200, seed=7
    )
    assert observed == pytest.approx(analysis.spearman(x, y))
    assert len(null) == 200
    # a strong relationship survives shuffling only rarely
    assert np.mean(np.abs(null) >= abs(observed)) < 0.1


def test_stratified_permutation_is_deterministic() -> None:
    rng = np.random.default_rng(2)
    x = rng.normal(size=30)
    y = rng.normal(size=30)
    regions = np.array(["980"] * 15 + ["981"] * 15)
    first = analysis.stratified_permutation(x, y, regions, reps=50, seed=3)[1]
    second = analysis.stratified_permutation(x, y, regions, reps=50, seed=3)[1]
    assert np.array_equal(first, second)


def test_bootstrap_interval_brackets_the_estimate() -> None:
    rng = np.random.default_rng(4)
    x = rng.normal(size=120)
    y = x + rng.normal(size=120)
    rhos, low, high = analysis.bootstrap_rho(x, y, reps=300, seed=5)
    assert len(rhos) == 300
    assert low < high
    assert low <= analysis.spearman(x, y) <= high


def test_cramers_v_on_known_table() -> None:
    # a 2x2 table whose chi-square is exactly 20 by hand
    table = np.array([[30, 10], [10, 30]], dtype=float)
    # Yates' correction is off here so the expected chi-square is exact; the
    # project's own tables are 4x2, where scipy never applies the correction.
    chi2, _, _, _ = stats.chi2_contingency(table, correction=False)
    assert chi2 == pytest.approx(20.0)
    assert analysis.cramers_v(chi2, table) == pytest.approx(np.sqrt(20 / 80))


def test_region_of_uses_three_digit_prefix() -> None:
    zips = pd.Series(["98134", "98004", "99163"])
    assert analysis.region_of(zips).tolist() == ["981", "980", "991"]


def test_latest_sale_per_vehicle_keeps_most_recent() -> None:
    sales = pd.DataFrame(
        {
            "DOL Vehicle ID": [1, 1, 2, 3],
            "TX_ORDER": [20240101, 20250601, 20230303, 20220101],
            "Sale Price": [10000, 15000, 20000, 25000],
        }
    )
    latest = analysis._latest_sale_per_vehicle(sales)
    assert len(latest) == 3
    by_id = latest.set_index("DOL Vehicle ID")["Sale Price"]
    assert by_id.loc[1] == 15000
    assert by_id.loc[2] == 20000
