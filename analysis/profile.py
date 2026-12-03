"""National profile volet: holding rates by sex and age, gender gap, first-time holders, multi-banking.

Source: BAM « Statistiques sur les comptes bancaires » (fact_profile_national, values typed from the
2-page yearly sheets, each with its origin). Holding rate = resident natural persons holding at least
one ACTIVE account (`resident_holders_active`: 15.0 M in 2023, 15.4 M in 2024, 16.5 M in 2025) / resident
adult population (15+). This is not `holders_pp_moroccan_resident` (page 1, all accounts, 16.5 M in 2024).
From 2024 BAM uses RGPH 2024 as denominator (26.8 M adults in 2024) instead of HCP projections (28.2 M
projected for 2024; 27.8 M was the 2023 projection used for the 2023 rate): see `rate_break`.
"""

from __future__ import annotations

import pandas as pd

from sources.base import PROCESSED_DIR

PROFILE = PROCESSED_DIR / "model" / "fact_profile_national.parquet"
BREAK_YEAR = 2024


def load() -> pd.DataFrame:
    return pd.read_parquet(PROFILE)


def _ind(p: pd.DataFrame, name: str) -> pd.Series:
    d = p[(p["indicator"] == name) & (p["sex"] == "all") & (p["age_group"] == "all")]
    return d.set_index("year")["value"]


def gender_series(p: pd.DataFrame) -> pd.DataFrame:
    """Holding rate (%) for all / men / women, gap in points and women-to-men ratio, by year."""
    h = p[(p["indicator"] == "holding_rate") & (p["age_group"] == "all")]
    w = h.pivot(index="year", columns="sex", values="value")[["all", "male", "female"]]
    w["gap_pts"] = w["male"] - w["female"]
    w["female_to_male"] = w["female"] / w["male"]
    w["after_break"] = w.index >= BREAK_YEAR
    return w


def rate_break(p: pd.DataFrame) -> pd.DataFrame:
    """Recompute the overall holding rate from its published inputs, and 2024 on the old (projection) basis.

    Columns: active holders (M), adult population (M), recomputed rate, published rate. Row "2024
    (projection)" divides the 2024 active holders by the 28.2 M HCP projection BAM quotes: the rate on
    the pre-break basis. The difference with the published 2024 rate is the part due to the denominator.
    Inputs are rounded to 0.1 M in BAM's text, so recomputed rates are good to about 0.3 point.
    """
    act, den = _ind(p, "resident_holders_active"), _ind(p, "adult_population_15plus")
    pub = _ind(p, "holding_rate")
    out = pd.DataFrame({"active_holders_m": act, "adult_population_m": den}).dropna()
    out["rate_recomputed_pct"] = out["active_holders_m"] / out["adult_population_m"] * 100
    out["rate_published_pct"] = pub.reindex(out.index)
    out.index = out.index.astype(str)
    proj = _ind(p, "adult_population_15plus_projection")
    if BREAK_YEAR in proj.index and BREAK_YEAR in act.index:
        out.loc[f"{BREAK_YEAR} (projection)"] = [act[BREAK_YEAR], proj[BREAK_YEAR],
                                                 act[BREAK_YEAR] / proj[BREAK_YEAR] * 100, float("nan")]
    return out


def holders_series(p: pd.DataFrame) -> pd.DataFrame:
    """Holders, women's share, first-time holders (and women's share), multi-banking, by year."""
    out = pd.DataFrame({
        "holders_moroccan_resident_m": _ind(p, "holders_pp_moroccan_resident") / 1e6,
        "holders_active_m": _ind(p, "resident_holders_active"),
        "women_share_holders_pct": _ind(p, "women_share_holders_pp"),
        "first_time_holders_k": _ind(p, "first_time_holders") / 1e3,
        "first_time_women_share_pct": _ind(p, "first_time_holders_women_share"),
    })
    multi = p[p["indicator"].str.startswith("holders_pp_with_")]
    multi = multi.assign(n=multi["indicator"].str.extract(r"with_(\d)")[0].astype(int))
    tot = multi.groupby("year")["value"].sum()
    out["multi_banked_pct"] = multi[multi["n"] >= 2].groupby("year")["value"].sum() / tot * 100
    out["first_time_women_k"] = out["first_time_holders_k"] * out["first_time_women_share_pct"] / 100
    # Women's share of first-time holders above their share of the stock = the stock gap is closing.
    out["first_time_vs_stock_pts"] = out["first_time_women_share_pct"] - out["women_share_holders_pct"]
    return out


def age_profile(p: pd.DataFrame) -> pd.DataFrame:
    """Holding rate by age group and sex (2023-2025: only years with labelled charts)."""
    a = p[(p["indicator"] == "holding_rate") & (p["age_group"] != "all") & (p["origin"] == "chart_label")]
    w = a.pivot_table(index=["year", "age_group"], columns="sex", values="value").reset_index()
    w["gap_pts"] = w["male"] - w["female"]
    return w
