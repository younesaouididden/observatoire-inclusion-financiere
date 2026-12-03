"""data.gov.ma — "Détail implantation bancaire" (Bank Al-Maghrib), ODbL.

One row per bank branch: region, province (2025 only), locality, bank,
category, branch code, name and address. Files for 31/12/2022 and
31/12/2025. Derived databases must be shared under ODbL.
"""

from __future__ import annotations

import json
import urllib.request

import pandas as pd

from .base import USER_AGENT, RawFile, Source, ValidationError

CKAN_API = "https://data.gov.ma/data/api/3/action/package_show?id=detail-implantation-bancaire-au-31-decembre-2022"

REGIONS_12 = {
    "TANGER-TETOUAN-AL HOCEIMA", "ORIENTAL", "FES-MEKNES", "RABAT-SALE-KENITRA",
    "BENI MELLAL-KHENIFRA", "CASABLANCA-SETTAT", "MARRAKECH-SAFI", "DRAA-TAFILALET",
    "SOUSS-MASSA", "GUELMIM-OUED NOUN", "LAAYOUNE-SAKIA EL HAMRA", "EDDAKHLA-OUED EDDAHAB",
}

COLUMNS = {
    "REGION": "region",
    "PREFECTURE / PROVINCE": "province",
    "LOCALITE": "locality",
    "BANQUE": "bank",
    "CATEGORIE": "category",
    "CODE GUICHET": "branch_code",
    "NOM GUICHET": "branch_name",
    "ADRESSE GUICHET": "address",
}


class BranchNetwork(Source):
    source_id = "datagov_implantation"
    licence = "ODbL 1.0 (data.gov.ma)"
    attribution = "Source : Bank Al-Maghrib via data.gov.ma (ODbL), téléchargé le {date}."

    def files(self) -> list[RawFile]:
        req = urllib.request.Request(CKAN_API, headers={"User-Agent": USER_AGENT})
        pkg = json.load(urllib.request.urlopen(req, timeout=60))["result"]
        out = []
        for res in pkg["resources"]:
            year = next((y for y in ("2022", "2025") if y in res["name"]), None)
            if year and res["format"].upper() == "XLSX":
                out.append(RawFile(url=res["url"], filename=f"implantation_{year}.xlsx", period=f"{year}-12"))
        return out

    @staticmethod
    def _read(path, year: int) -> pd.DataFrame:
        raw = pd.read_excel(path, header=None, dtype=str)
        header_row = raw.index[raw.apply(lambda r: "REGION" in r.values, axis=1)][0]
        df = raw.iloc[header_row + 1 :].copy()
        df.columns = [str(c).strip() for c in raw.iloc[header_row]]
        df = df.rename(columns=COLUMNS)
        df = df[[c for c in COLUMNS.values() if c in df.columns]]
        df = df.dropna(subset=["bank"])
        for c in df.columns:
            df[c] = df[c].astype(str).str.replace("_x000D_", " ").str.split().str.join(" ")
        df["year"] = year
        return df

    def extract(self) -> pd.DataFrame:
        frames = [self._read(self.raw_dir / f"implantation_{y}.xlsx", y) for y in (2022, 2025)]
        return pd.concat(frames, ignore_index=True)

    def validate(self, df: pd.DataFrame) -> None:
        regions = set(df["region"].unique())
        if regions != REGIONS_12:
            raise ValidationError(f"Unexpected regions: {regions ^ REGIONS_12}")
        counts = df.groupby("year").size().to_dict()
        # Expected counts checked by hand on 2026-12-02
        expected = {2022: 5914, 2025: 5550}
        if counts != expected:
            raise ValidationError(f"Row counts {counts} != expected {expected}")
        conv_2025 = ((df["year"] == 2025) & (df["category"] == "BANQUE CONVENTIONNELLE")).sum()
        # Must equal the national total of the BAM monthly locality table, Dec 2025
        if conv_2025 != 5331:
            raise ValidationError(f"2025 conventional branches = {conv_2025}, expected 5331 (BAM Dec 2025)")
