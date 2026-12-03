"""End-to-end checks on the archived PDFs (skipped when raw/ has not been downloaded).

Expected values were read by hand in the PDFs on 2026-12-02 (manual sample check).
"""

from pathlib import Path

import pytest

from sources.base import RAW_DIR
from sources.bkam_localites import check_accounts, check_branches, parse_accounts_pdf, parse_branches_pdf

GUICHETS_2025 = RAW_DIR / "bkam_guichets_localites" / "guichets_localites_2025-12.pdf"
COMPTES_2024 = RAW_DIR / "bkam_comptes_localites" / "comptes_localites_2024.pdf"


@pytest.mark.skipif(not GUICHETS_2025.exists(), reason="raw BAM PDF not downloaded")
def test_branches_2025_sample():
    main, annex = parse_branches_pdf(GUICHETS_2025)
    total = main[main["kind"] == "total"].iloc[0]
    assert (total["branches"], total["deposits_kmad"], total["credits_kmad"]) == (5331, 1_370_966_004, 1_245_986_691)
    row = main[main["locality"] == "AGADIR"].iloc[0]
    assert (row["locality_code"], row["branches"], row["deposits_kmad"], row["credits_kmad"]) == ("010", 172, 41_534_001, 29_110_965)
    row = main[main["locality"] == "ZMAMRA"].iloc[0]
    assert (row["branches"], row["deposits_kmad"], row["credits_kmad"]) == (5, 844_795, 194_853)
    assert annex.set_index("locality").loc["ADREJ", "branches"] == 1
    df = main.assign(year=2025)
    import pandas as pd

    df = pd.concat([df, annex.assign(kind="annex", year=2025)])
    assert check_branches(df)["ok"].all()


@pytest.mark.skipif(not COMPTES_2024.exists(), reason="raw BAM PDF not downloaded")
def test_accounts_2024_sample():
    df = parse_accounts_pdf(COMPTES_2024).assign(year=2024)
    tot = df[(df["kind"] == "total") & (df["folio"] == 6) & (df["segment"] == "total")].iloc[0]
    assert tot["n_accounts"] == 35_583_226
    agadir = df[(df["locality"] == "AGADIR") & (df["folio"] == 1)].set_index("segment")
    assert agadir.loc["mad_resident", "n_accounts"] == 492_048
    assert agadir.loc["mad_resident", "amount_kmad"] == 15_545_777
    assert agadir.loc["total", "n_accounts"] == 552_200
    assert check_accounts(df)["ok"].all()


FINDEX_DIR = RAW_DIR / "findex"


@pytest.mark.skipif(not any(FINDEX_DIR.rglob("*.csv")) if FINDEX_DIR.exists() else True, reason="Findex microdata not downloaded")
def test_findex_csv_reads_and_validates():
    from sources.findex import Findex2025Morocco

    src = Findex2025Morocco()
    df = src.extract()
    src.validate(df)
    w = df["wgt"]
    rate = (df["account"] * w).sum() / w.sum()
    assert 0.40 < rate < 0.50  # 44.4 % weighted, checked 2026-12-02
