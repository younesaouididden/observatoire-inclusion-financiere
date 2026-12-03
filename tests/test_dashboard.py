"""The dashboard tables are publishable: no locality-level BAM data, no Findex microdata."""

from pathlib import Path

import pandas as pd
import pytest

DATA = Path(__file__).resolve().parents[1] / "dashboard" / "data"
TABLES = sorted(DATA.glob("*.parquet"))


@pytest.mark.skipif(not TABLES, reason="run python -m dashboard.export first")
@pytest.mark.parametrize("path", TABLES, ids=lambda p: p.stem)
def test_no_locality_or_microdata(path):
    df = pd.read_parquet(path)
    forbidden = {"locality", "locality_code", "locality_name_bam", "wgt", "economy", "account"}
    assert not forbidden & set(df.columns)
    assert len(df) < 2000  # aggregates only (largest: 75 provinces x 12 years)


@pytest.mark.skipif(not TABLES, reason="run python -m dashboard.export first")
def test_every_province_has_a_shape_and_a_group():
    p = pd.read_parquet(DATA / "dim_province.parquet")
    assert len(p) == 75 and p["iso_code"].notna().all() and p["typology_group"].between(1, 4).all()
