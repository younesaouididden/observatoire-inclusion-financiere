"""World Bank — Global Findex 2025, Morocco microdata (MAR_2024_FINDEX_v02_M).

Download is manual: the user must accept the Microdata Library terms at
https://microdata.worldbank.org/index.php/catalog/7949/get-microdata
and save the data file anywhere under raw/findex/ (CSV, Stata or SPSS;
the CSV export MAR_2024_FINDEX_v02_M_CSV/ is the one used). Microdata must NEVER be
redistributed (raw/ is git-ignored); only aggregates and model results
are published.

Citation required: Development Research Group, Finance and Private Sector
Development Unit (World Bank). Morocco - The Global Findex Database 2025
(FINDEX 2025). Ref: MAR_2024_FINDEX_v02_M. Downloaded from [uri] on [date].
"""

from __future__ import annotations

import pandas as pd

from .base import RawFile, Source, ValidationError

KEEP = [
    "wgt", "female", "age", "educ", "inc_q", "emp_in", "urbanicity",
    "account", "account_fin", "account_mob", "dig_account",
    "fin11a", "fin11b", "fin11c", "fin11d", "fin11e", "fin11f",
    "internet_use", "con1", "fin46", "fin17a", "fin22a",
]

N_RESPONDENTS = 1014  # from the study metadata, checked 2026-12-02


class Findex2025Morocco(Source):
    source_id = "findex"
    licence = "World Bank Microdata Library terms (no redistribution)"
    attribution = (
        "Source : Banque mondiale, Global Findex 2025, Maroc, réf. MAR_2024_FINDEX_v02_M, téléchargé le {date}."
    )

    def files(self) -> list[RawFile]:
        return []  # manual download, see module docstring

    def download(self, overwrite: bool = False, pause: float = 1.0):
        # CSV first: the project keeps the data part pure Python (no Stata/SPSS needed)
        order = {".csv": 0, ".dta": 1, ".sav": 2}
        files = sorted(
            (p for p in self.raw_dir.rglob("*") if p.is_file() and p.suffix.lower() in order),
            key=lambda p: (order[p.suffix.lower()], str(p)),
        )
        if not files:
            raise FileNotFoundError(
                "Findex file missing: download it manually (terms to accept) into " + str(self.raw_dir)
            )
        return files

    def extract(self) -> pd.DataFrame:
        path = self.download()[0]
        if path.suffix.lower() == ".dta":
            df = pd.read_stata(path, convert_categoricals=False)
        elif path.suffix.lower() == ".sav":
            df = pd.read_spss(path, convert_categoricals=False)
        else:
            df = pd.read_csv(path, low_memory=False)
        if "economycode" in df.columns and set(df["economycode"].dropna().unique()) != {"MAR"}:
            raise ValidationError(f"{path.name}: not Morocco only ({df['economycode'].unique()[:5]})")
        return df[[c for c in KEEP if c in df.columns]]

    def validate(self, df: pd.DataFrame) -> None:
        if len(df) != N_RESPONDENTS:
            raise ValidationError(f"{len(df)} rows, expected {N_RESPONDENTS}")
        missing = set(KEEP) - set(df.columns)
        if missing:
            raise ValidationError(f"Missing variables: {sorted(missing)}")
        # weights are normalised to the sample size by the World Bank
        if abs(df["wgt"].sum() - N_RESPONDENTS) > 1 or (df["wgt"] <= 0).any():
            raise ValidationError(f"Unexpected weights (sum {df['wgt'].sum():.1f})")
        for col in ["account", "account_fin", "account_mob", "dig_account"]:
            bad = set(df[col].dropna().unique()) - {0, 1}
            if bad:
                raise ValidationError(f"{col}: non-binary values {sorted(bad)}")
        if set(df["female"].unique()) - {1, 2} or set(df["urbanicity"].dropna().unique()) - {1, 2}:
            raise ValidationError("female/urbanicity: unexpected codes")
