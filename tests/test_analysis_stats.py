import pandas as pd
import pytest

from analysis.stats import concentration_gini, hhi, top_k_share, weighted_cv


def test_gini_zero_when_resource_follows_population():
    pop = pd.Series([100, 300, 600])
    assert concentration_gini(pop * 2.5, pop) == pytest.approx(0.0, abs=1e-12)


def test_gini_two_units_all_in_one():
    # Two equal populations, all of the resource in one: Lorenz goes (0,0) -> (0.5,0) -> (1,1), G = 0.5
    assert concentration_gini(pd.Series([0, 10]), pd.Series([50, 50])) == pytest.approx(0.5)


def test_hhi_and_top_share():
    s = pd.Series([50, 30, 20])
    assert hhi(s) == pytest.approx(50**2 + 30**2 + 20**2)
    assert hhi(pd.Series([1, 1, 1, 1])) == pytest.approx(2500)
    assert top_k_share(s, 2) == pytest.approx(0.8)


def test_weighted_cv_zero_for_constant_ratio():
    assert weighted_cv(pd.Series([2.0, 2.0, 2.0]), pd.Series([1, 5, 9])) == pytest.approx(0.0)
