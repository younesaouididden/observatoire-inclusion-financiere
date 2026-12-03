"""HCP — Population légale RGPH 2024 by region, province/prefecture and commune.

Excel published with decree n° 2.24.1009. Columns: territorial unit,
Moroccans, foreigners, population, households, geographic code.
Total: 36,828,330 inhabitants, 9,275,038 households (checked 2026-12-02).

Open item: the 15+ population by province (denominator "per adult") is
not in this file. https://resultats2024.rgphapps.ma/ (DEMOGRAPHIE table)
gives "Part de la population de moins de 15 ans (%)" by region, province
and commune; adults = population * (1 - share_under_15). Export to do
from the dashboard (share is on municipal population, not legal).
"""

from __future__ import annotations

import pandas as pd

from .base import RawFile, Source, ValidationError

URL_XLSX = "https://www.hcp.ma/file/242341/"
PAGE = (
    "https://www.hcp.ma/Population-legale-du-Royaume-du-Maroc-repartie-par-regions-"
    "provinces-et-prefectures-et-communes-selon-les-resultats-du_a3974.html"
)

NATIONAL_TOTAL = 36_828_330


class LegalPopulation2024(Source):
    source_id = "hcp_population_legale_2024"
    licence = "HCP — conditions de réutilisation à vérifier (citation de la source)"
    attribution = "Source : HCP, RGPH 2024, population légale, téléchargé le {date}."

    def files(self) -> list[RawFile]:
        return [RawFile(url=URL_XLSX, filename="population_legale_rgph2024.xlsx", period="2024-09")]

    # The sheet stacks 7 blocks, each opening with an "Ensemble du territoire
    # national" row (checked on the file downloaded 2026-12-02):
    #   0-2: regions (total, urban, rural)
    #   3-5: regions + provinces/prefectures (total, urban, rural)
    #   6:   regions + provinces + communes (total)
    BLOCKS = [
        ("region", "total"), ("region", "urban"), ("region", "rural"),
        ("province", "total"), ("province", "urban"), ("province", "rural"),
        ("commune", "total"),
    ]

    def extract(self) -> pd.DataFrame:
        raw = pd.read_excel(self.raw_dir / "population_legale_rgph2024.xlsx", header=None)
        df = raw.iloc[7:, [0, 1, 2, 3, 4, 6]].copy()
        df.columns = ["unit", "moroccans", "foreigners", "population", "households", "geo_code"]
        df = df.dropna(subset=["population"])
        df["unit"] = df["unit"].astype(str).str.strip()
        df["geo_code"] = df["geo_code"].astype("string").str.replace(r"\.0$", "", regex=True).str.strip()
        # plain numpy dtypes: pandas 3 + pyarrow strings give bool[pyarrow], which has no cumsum
        is_national = (df["geo_code"].isna() | (df["geo_code"] == "")).fillna(True).astype("int64")
        df["block"] = is_national.cumsum() - 1
        if df["block"].max() != len(self.BLOCKS) - 1:
            raise ValidationError(f"Expected {len(self.BLOCKS)} blocks, found {df['block'].max() + 1}")
        code_len = df["geo_code"].str.len().fillna(0).astype("int64")
        level = pd.Series("commune", index=df.index)
        level[code_len == 0] = "national"
        level[code_len.between(1, 2)] = "region"
        level[code_len.between(4, 5)] = "province"
        df["level"] = level
        df["milieu"] = df["block"].map(lambda b: self.BLOCKS[b][1])
        # Keep each level from the first block where it appears in detail
        keep = (
            ((df["level"] == "national") & df["block"].isin([0, 1, 2]))
            | ((df["level"] == "region") & df["block"].isin([0, 1, 2]))
            | ((df["level"] == "province") & df["block"].isin([3, 4, 5]))
            | ((df["level"] == "commune") & (df["block"] == 6))
        )
        df = df[keep].drop(columns="block")
        df["unit"] = df["unit"].str.replace(r"\s*\(milieu (urbain|rural)\)", "", regex=True)
        for c in ["moroccans", "foreigners", "population", "households"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        return df.reset_index(drop=True)

    def validate(self, df: pd.DataFrame) -> None:
        tot = df[df["milieu"] == "total"]
        nat = tot.loc[tot["level"] == "national", "population"]
        if len(nat) != 1 or int(nat.iloc[0]) != NATIONAL_TOTAL:
            raise ValidationError(f"National total {list(nat)} != {NATIONAL_TOTAL}")
        for level, expected_n in [("region", 12), ("province", 75)]:
            sub = tot[tot["level"] == level]
            if len(sub) != expected_n:
                raise ValidationError(f"{len(sub)} {level} rows, expected {expected_n}")
            if int(sub["population"].sum()) != NATIONAL_TOTAL:
                raise ValidationError(f"Sum of {level} populations != national total")
        prov = df[df["level"] == "province"].pivot_table(
            index="geo_code", columns="milieu", values="population", aggfunc="sum"
        ).fillna(0)
        gap = (prov["urban"] + prov["rural"] - prov["total"]).abs()
        if (gap > 0).any():
            raise ValidationError(f"urban + rural != total for provinces {list(gap[gap > 0].index)}")
