"""Second review (D10): the published figures stay consistent with the note and with their sources.

Tests on versioned inputs (data/manual, resultats/) always run; tests on the dashboard tables skip
until `python -m dashboard.export` has been run.
"""

from pathlib import Path

import pandas as pd
import pytest

from analysis import profile as P
from analysis.territory import _mre_share

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dashboard" / "data"
TABLES3 = sorted((ROOT / "resultats" / "phase3" / "tables").glob("*.csv"))
NOTE_FIGURES = ROOT / "resultats" / "phase4" / "chiffres_cles_note.csv"
HAS_EXPORT = (DATA / "kpi_headlines.parquet").exists()


@pytest.mark.parametrize("path", TABLES3, ids=lambda p: p.stem)
def test_published_tables_have_no_locality_data(path):
    """Phase 3 tables are published: no BAM locality rows, no commune populations copied from HCP tables."""
    cols = set(pd.read_csv(path, nrows=0).columns)
    assert not {"locality", "locality_code", "locality_name_bam", "population_commune", "wgt"} & cols


def test_holding_rate_recomputes_from_bam_inputs():
    """Published BAM rates = active holders / adults within 1 point; 2024 on the old basis ~ 54.6 % (D5)."""
    p = pd.read_csv(ROOT / "data" / "manual" / "bkam_profil_national.csv")
    rb = P.rate_break(p)
    published = rb.dropna(subset=["rate_published_pct"])
    assert len(published) >= 4
    assert (published["rate_recomputed_pct"] - published["rate_published_pct"]).abs().max() <= 1.0
    assert rb.loc["2024 (projection)", "rate_recomputed_pct"] == pytest.approx(54.6, abs=0.05)


def test_gender_gap_2025_is_23_points():
    p = pd.read_csv(ROOT / "data" / "manual" / "bkam_profil_national.csv")
    g = P.gender_series(p)
    assert g.loc[2025, "gap_pts"] == 23
    assert round(g.loc[2025, "female_to_male"], 2) == 0.68


@pytest.mark.skipif(not HAS_EXPORT, reason="run python -m dashboard.export first")
def test_dashboard_headlines_match_the_note():
    h = pd.read_parquet(DATA / "kpi_headlines.parquet").set_index("key")["value"]
    for r in pd.read_csv(NOTE_FIGURES).itertuples():
        assert round(float(h[r.key]), int(r.decimals)) == pytest.approx(r.value), r.key


@pytest.mark.skipif(not HAS_EXPORT, reason="run python -m dashboard.export first")
def test_regions_add_up_to_the_national_branch_count():
    r = pd.read_parquet(DATA / "fact_region_year.parquet")
    n = pd.read_parquet(DATA / "fact_national_year.parquet")
    assert r.loc[r["year"] == 2025, "branches"].sum() == 5331
    if "branches" in n.columns:
        assert n.loc[n["year"] == 2025, "branches"].sum() == 5331


def test_resident_filter_excludes_mre_and_other_nonresidents():
    """Per-inhabitant ratios use residents only (D4): the MRE share is computed on core accounts only."""
    rows = []
    for seg, n in [("mad_resident", 60), ("fx_resident", 10), ("mad_mre", 20), ("fx_mre", 5),
                   ("mad_other_nonresident", 5)]:
        rows.append(dict(year=2024, region_code="R1", account_type="cheque", segment=seg,
                         n_accounts=n, amount_kmad=n * 10))
    rows.append(dict(year=2024, region_code="R1", account_type="cheque", segment="total",
                     n_accounts=100, amount_kmad=1000))  # subtotal: must not be double-counted
    rows.append(dict(year=2024, region_code="R1", account_type="other", segment="mad_mre",
                     n_accounts=1000, amount_kmad=1))  # not a core account type
    rows.append(dict(year=2023, region_code="R1", account_type="cheque", segment="mad_mre",
                     n_accounts=1000, amount_kmad=1))  # other year
    s = _mre_share({"fact_accounts_locality": pd.DataFrame(rows)}, "region", 2024).loc["R1"]
    assert s["mre_share_accounts"] == pytest.approx(0.25)
    assert s["nonresident_share_accounts"] == pytest.approx(0.30)
    assert s["nonresident_share_amount"] == pytest.approx(0.30)
