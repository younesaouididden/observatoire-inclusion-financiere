"""Territorial reference: BAM locality -> province/prefecture -> region (12 regions, 2015 division).

How the correspondence is built (no manual list to maintain):
1. data.gov.ma 2025 ("Détail implantation bancaire") gives, for every branch,
   its locality, province and region. The first 3 digits of the 7-digit
   branch code are the BAM locality code used in the BAM PDFs (checked: all
   226 coded localities of the Dec. 2025 table match, with the same number
   of conventional branches).
2. Localities that no longer appear in 2025 are looked up in the 2022 file
   (region only, no province column), then by name in the HCP commune list
   (accepted only when every commune with that name lies in one province,
   and in the region given by data.gov.ma 2022 when there is one).
4. The few remaining cases are listed, with their justification, in
   data/manual/locality_overrides.csv.
3. Province names are matched to the HCP RGPH 2024 geographic codes with a
   normalised key (accents, "Province de", punctuation removed). Region code
   = province code without its last 3 digits.
"""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

from sources.base import ROOT, ValidationError

OVERRIDES = ROOT / "data" / "manual" / "locality_overrides.csv"


def norm_key(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().upper()
    s = re.sub(r"^(PROVINCE|PREFECTURE|REGION)\s+(DE LA |DE L'|DE |D'|DU |DES )?", "", s)
    return re.sub(r"[^A-Z0-9]", "", s)


def build_provinces(hcp: pd.DataFrame) -> pd.DataFrame:
    """dim_province from HCP: province_code, province_name, region_code, region_name, populations."""
    tot = hcp[hcp["milieu"] == "total"]
    reg = tot[tot["level"] == "region"][["geo_code", "unit"]].rename(columns={"geo_code": "region_code", "unit": "region_name"})
    reg["region_name"] = reg["region_name"].str.replace(r"^Région (de |d'|du |de l')", "", regex=True)
    prov = hcp[hcp["level"] == "province"].pivot_table(
        index=["geo_code", "unit"], columns="milieu", values="population", aggfunc="sum"
    ).reset_index()
    prov.columns.name = None
    prov = prov.rename(columns={"geo_code": "province_code", "unit": "province_name", "total": "population",
                                "urban": "population_urban", "rural": "population_rural"})
    prov["province_name"] = prov["province_name"].str.replace(r"^(Province|Préfecture) (de |d')", "", regex=True)
    prov["region_code"] = prov["province_code"].str[:-3]
    prov = prov.merge(reg, on="region_code", how="left")
    prov["key"] = prov["province_name"].map(norm_key)
    if prov["region_name"].isna().any() or len(prov) != 75:
        raise ValidationError("HCP provinces: bad region join or count")
    return prov


def commune_index(hcp: pd.DataFrame, provinces: pd.DataFrame) -> pd.Series:
    """Normalised commune name -> province code, for names found in a single province."""
    codes = set(provinces["province_code"])
    c = hcp[hcp["level"] == "commune"].copy()
    c["name"] = c["unit"].str.replace(r"^(Commune|Arrondissement|Municipalité|Cercle)\s+(de |d'|du |des )?", "", regex=True)
    c["key"] = c["name"].map(norm_key)

    def province_of(code: str):
        for n in (5, 4):
            if code[:n] in codes:
                return code[:n]
        return None

    c["province_code"] = c["geo_code"].map(province_of)
    g = c.dropna(subset=["province_code"]).groupby("key")["province_code"].agg(lambda s: sorted(set(s)))
    g = g[g.map(len) == 1]
    return g.map(lambda v: v[0])


def build_localities(datagov: pd.DataFrame, provinces: pd.DataFrame, codes_seen: pd.DataFrame,
                     communes: pd.Series | None = None) -> pd.DataFrame:
    """dim_locality: one row per BAM locality code seen in any BAM table.

    `codes_seen` has columns locality_code, locality (BAM spelling, latest year).
    """
    d = datagov.copy()
    d["locality_code"] = d["branch_code"].str.zfill(7).str[:3]
    d25 = d[d["year"] == 2025].groupby("locality_code").agg(
        datagov_locality=("locality", "first"), province=("province", "first"), region_bam=("region", "first")
    )
    d22 = d[d["year"] == 2022].groupby("locality_code").agg(
        datagov_locality=("locality", "first"), region_bam=("region", "first")
    )
    for ref in (d25, d22):
        if (ref.index.duplicated()).any():
            raise ValidationError("locality code not unique in data.gov.ma")
    out = codes_seen.drop_duplicates("locality_code").set_index("locality_code")
    out = out.join(d25, how="left")
    missing = out["province"].isna()
    fill = d22.reindex(out.index[missing])
    out.loc[missing, "datagov_locality"] = fill["datagov_locality"]
    out.loc[missing, "region_bam"] = fill["region_bam"]
    out["mapping_source"] = "datagov_2025_code"
    out.loc[missing & out["region_bam"].notna(), "mapping_source"] = "datagov_2022_code"
    out.loc[out["region_bam"].isna(), "mapping_source"] = "unmapped"
    out = out.reset_index()
    pkey = provinces.set_index("key")
    out["province_code"] = out["province"].map(lambda p: pkey["province_code"].get(norm_key(p)) if pd.notna(p) else None)
    if communes is not None:
        need = out["province_code"].isna()
        found = out.loc[need, "locality"].map(norm_key).map(communes)
        out.loc[need, "province_code"] = found
        out.loc[need & found.notna(), "mapping_source"] = "hcp_commune_name"
    # a name match must agree with the region given by data.gov.ma 2022, when there is one
    reg_of = provinces.set_index("province_code")["region_name"].map(norm_key)
    by_name = out["mapping_source"] == "hcp_commune_name"
    clash = by_name & out["region_bam"].notna() & (
        out["province_code"].map(reg_of) != out["region_bam"].map(norm_key))
    if clash.any():
        raise ValidationError(f"Name match contradicts data.gov.ma region: {out.loc[clash, 'locality'].tolist()}")
    overrides = pd.read_csv(OVERRIDES, dtype=str)
    for _, o in overrides.iterrows():
        m = (out["locality_code"] == o["locality_code"]) & out["province_code"].isna()
        out.loc[m, "province_code"] = o["province_code"]
        out.loc[m, "mapping_source"] = "manual_override"
    bad = out["province"].notna() & out["province_code"].isna()
    if bad.any():
        raise ValidationError(f"Provinces not matched to HCP: {sorted(out.loc[bad, 'province'].unique())}")
    return out
