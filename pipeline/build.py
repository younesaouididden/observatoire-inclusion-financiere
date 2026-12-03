"""Star schema in Parquet + DuckDB, built from the validated source tables.

Tables (data/processed/model/*.parquet and data/observatoire.duckdb):

Dimensions
- dim_region      12 regions (HCP code, name, population RGPH 2024)
- dim_province    75 provinces/prefectures (HCP code, region, population total/urban/rural)
- dim_locality    BAM locality code -> province -> region, with how the match was made
- dim_time        years covered by at least one source

Facts (internal: locality level, NOT for publication — see docs/sources.md)
- fact_branches_locality     BAM branches / deposits / credits by locality, December, 2016-2025
- fact_accounts_locality     BAM deposit accounts by locality, type and residence, December, 2014-2024
- fact_branches_datagov      data.gov.ma branch list aggregated by province, bank category, 2022 & 2025
- fact_profile_national      BAM national holding rates by sex / age, 2018-2025 (with origin of each value)

Indicators (publishable aggregates)
- ind_province_year          per province and year: branches, deposits, credits, deposit accounts,
                             and ratios per 10,000 inhabitants (RGPH 2024). Main account series:
                             deposit_accounts_core (folios 1-4, excludes "autres comptes créditeurs");
                             per-inhabitant series: deposit_accounts_core_resident (residents only, D4)
- ind_region_year            same by region
"""

from __future__ import annotations

import datetime as dt

import duckdb
import pandas as pd

from sources.base import PROCESSED_DIR, ROOT, ValidationError

from .geography import build_localities, build_provinces, commune_index, norm_key

MODEL_DIR = PROCESSED_DIR / "model"
DB_PATH = ROOT / "data" / "observatoire.duckdb"

CORE_ACCOUNT_TYPES = ["cheque", "current", "savings", "term"]
RESIDENT_SEGMENTS = ["mad_resident", "fx_resident"]

BREAK_NOTES = {
    2015: "Tableau mensuel guichets/dépôts/crédits absent pour 2015",
    2024: "Statistiques nationales BAM : dénominateur RGPH 2024 au lieu des projections (rupture)",
}


def _annex_to_locality(annex: pd.DataFrame, datagov: pd.DataFrame) -> pd.DataFrame:
    """Map small localities (< 3 banks, no BAM code) to a province by name, via data.gov.ma 2025, then 2022."""
    ref = datagov.assign(key=datagov["locality"].map(norm_key))
    r25 = ref[ref["year"] == 2025].groupby("key").agg(province=("province", "first"), region_bam=("region", "first"))
    r22 = ref[ref["year"] == 2022].groupby("key").agg(region_bam=("region", "first"))
    a = annex.assign(key=annex["locality"].map(norm_key))
    a = a.join(r25, on="key")
    miss = a["region_bam"].isna()
    a.loc[miss, "region_bam"] = a.loc[miss, "key"].map(r22["region_bam"])
    a["mapping_source"] = "datagov_2025_name"
    a.loc[miss & a["region_bam"].notna(), "mapping_source"] = "datagov_2022_name"
    a.loc[a["region_bam"].isna(), "mapping_source"] = "unmapped"
    return a.drop(columns="key")


def build(sources: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    hcp, datagov = sources["hcp"], sources["datagov"]
    branches, accounts, profile = sources["branches"], sources["accounts"], sources["profile"]

    dim_province = build_provinces(hcp)
    tot = hcp[(hcp["milieu"] == "total") & (hcp["level"] == "region")]
    dim_region = dim_province.groupby(["region_code", "region_name"], as_index=False)[
        ["population", "population_urban", "population_rural"]].sum()
    if int(dim_region["population"].sum()) != int(tot["population"].sum()):
        raise ValidationError("Region populations do not add up")
    bam_region = (datagov[datagov["year"] == 2025].assign(lc=datagov["branch_code"].str.zfill(7).str[:3])
                  [["region", "province"]].drop_duplicates())
    prov_key = dim_province.set_index("key")
    bam_region["region_code"] = bam_region["province"].map(lambda p: prov_key["region_code"].get(norm_key(p)))
    region_name_bam = bam_region.dropna().drop_duplicates("region").set_index("region")["region_code"]
    dim_region["region_name_bam"] = dim_region["region_code"].map({v: k for k, v in region_name_bam.items()})

    # --- localities -----------------------------------------------------------
    coded = pd.concat([
        branches.loc[branches["kind"] == "locality", ["year", "locality_code", "locality"]],
        accounts.loc[(accounts["kind"] == "locality") & accounts["locality_code"].notna(), ["year", "locality_code", "locality"]],
    ]).sort_values("year").drop_duplicates("locality_code", keep="last")
    communes = commune_index(hcp, dim_province)
    dim_locality = build_localities(datagov, dim_province, coded[["locality_code", "locality"]], communes)
    dim_locality["region_code"] = dim_locality["province_code"].str[:-3]
    no_prov = dim_locality["region_code"].isna() & dim_locality["region_bam"].notna()
    dim_locality.loc[no_prov, "region_code"] = dim_locality.loc[no_prov, "region_bam"].map(region_name_bam)
    dim_locality = dim_locality.rename(columns={"locality": "locality_name_bam"})

    # --- facts ------------------------------------------------------------------
    fb = branches[branches["kind"].isin(["locality", "annex"])].copy()
    annex = _annex_to_locality(fb[fb["kind"] == "annex"], datagov)
    annex["province_code"] = annex["province"].map(lambda p: prov_key["province_code"].get(norm_key(p)) if pd.notna(p) else None)
    need = annex["province_code"].isna()
    found = annex.loc[need, "locality"].map(norm_key).map(communes)
    annex.loc[need, "province_code"] = found
    annex.loc[need & found.notna(), "mapping_source"] = "hcp_commune_name"
    # same locality printed with a code in another BAM table (e.g. the 2017 account table lists every locality)
    bam_names = dim_locality.dropna(subset=["province_code"]).assign(key=lambda d: d["locality_name_bam"].map(norm_key))
    bam_names = bam_names.groupby("key")["province_code"].agg(lambda s: sorted(set(s)))
    bam_names = bam_names[bam_names.map(len) == 1].map(lambda v: v[0])
    need = annex["province_code"].isna()
    found = annex.loc[need, "locality"].map(norm_key).map(bam_names)
    annex.loc[need, "province_code"] = found
    annex.loc[need & found.notna(), "mapping_source"] = "bam_code_name"
    annex["region_code"] = annex["province_code"].str[:-3]
    m = annex["region_code"].isna() & annex["region_bam"].notna()
    annex.loc[m, "region_code"] = annex.loc[m, "region_bam"].map(region_name_bam)
    loc = fb[fb["kind"] == "locality"].merge(
        dim_locality[["locality_code", "province_code", "region_code", "mapping_source"]], on="locality_code", how="left")
    fact_branches = pd.concat([
        loc,
        annex[fb.columns.tolist() + ["province_code", "region_code", "mapping_source"]],
    ], ignore_index=True)[["year", "kind", "locality_code", "locality", "province_code", "region_code",
                          "mapping_source", "branches", "deposits_kmad", "credits_kmad"]]
    other = branches[branches["kind"] == "other"][["year", "deposits_kmad", "credits_kmad"]]

    fa = accounts[(accounts["kind"] == "locality")].merge(
        dim_locality[["locality_code", "province_code", "region_code", "mapping_source"]], on="locality_code", how="left")
    fact_accounts = fa[["year", "locality_code", "locality", "province_code", "region_code", "mapping_source",
                        "account_type", "segment", "n_accounts", "amount_kmad"]]

    dg = datagov.copy()
    dg["province_code"] = dg["province"].map(lambda p: prov_key["province_code"].get(norm_key(p)) if pd.notna(p) else None)
    dg["region_code"] = dg["province_code"].str[:-3]
    dg.loc[dg["region_code"].isna(), "region_code"] = dg.loc[dg["region_code"].isna(), "region"].map(region_name_bam)
    fact_dg = dg.groupby(["year", "region_code", "province_code", "category"], dropna=False).size().rename("branches").reset_index()

    fact_profile = profile.copy()

    # --- indicators ---------------------------------------------------------------
    def indicators(level: str, dim: pd.DataFrame) -> pd.DataFrame:
        key = f"{level}_code"
        b = fact_branches.groupby(["year", key], dropna=False)[["branches", "deposits_kmad", "credits_kmad"]].sum(min_count=1)
        a = (fact_accounts[(fact_accounts["account_type"] == "total") & (fact_accounts["segment"] == "total")]
             .groupby(["year", key], dropna=False)[["n_accounts", "amount_kmad"]].sum(min_count=1)
             .rename(columns={"n_accounts": "deposit_accounts", "amount_kmad": "deposit_accounts_amount_kmad"}))
        # Main account series (decision of 2026-12-02): cheque + current + savings + term (folios 1-4).
        # Folio 5 "autres comptes créditeurs" is excluded: x4.8 in Dec. 2022 (scope change), see docs/decisions.md.
        core = (fact_accounts[fact_accounts["account_type"].isin(CORE_ACCOUNT_TYPES) & (fact_accounts["segment"] == "total")]
                .groupby(["year", key], dropna=False)[["n_accounts", "amount_kmad"]].sum(min_count=1)
                .rename(columns={"n_accounts": "deposit_accounts_core", "amount_kmad": "deposit_accounts_core_amount_kmad"}))
        # Residents only (decision D4, 2026-12-02): the denominator is the resident population, so per-inhabitant
        # ratios use the resident segments (MAD + foreign currency). MRE and other non-residents are excluded
        # (up to 35 % of accounts in Driouch in 2024).
        res = (fact_accounts[fact_accounts["account_type"].isin(CORE_ACCOUNT_TYPES) & fact_accounts["segment"].isin(RESIDENT_SEGMENTS)]
               .groupby(["year", key], dropna=False)[["n_accounts", "amount_kmad"]].sum(min_count=1)
               .rename(columns={"n_accounts": "deposit_accounts_core_resident",
                                "amount_kmad": "deposit_accounts_core_resident_amount_kmad"}))
        out = b.join(core, how="outer").join(res, how="outer").join(a, how="outer").reset_index()
        out = out.merge(dim[[key, f"{level}_name", "population"]], on=key, how="left")
        out["deposit_accounts_core_per_1000"] = out["deposit_accounts_core"] / out["population"] * 1e3
        out["deposit_accounts_core_resident_per_1000"] = out["deposit_accounts_core_resident"] / out["population"] * 1e3
        out["resident_deposits_mad_per_inhabitant"] = out["deposit_accounts_core_resident_amount_kmad"] * 1e3 / out["population"]
        out["branches_per_10k"] = out["branches"] / out["population"] * 1e4
        out["deposits_mad_per_inhabitant"] = out["deposits_kmad"] * 1e3 / out["population"]
        out["credits_mad_per_inhabitant"] = out["credits_kmad"] * 1e3 / out["population"]
        out["deposit_accounts_per_1000"] = out["deposit_accounts"] / out["population"] * 1e3
        out["denominator"] = "Population légale RGPH 2024 (toutes années)"
        out["break_note"] = out["year"].map(BREAK_NOTES).fillna("")
        return out

    ind_province = indicators("province", dim_province)
    ind_region = indicators("region", dim_region)

    years = sorted(set(fact_branches["year"]) | set(fact_accounts["year"]) | set(fact_profile["year"]) | {2015})
    dim_time = pd.DataFrame({"year": years})
    dim_time["has_branch_table"] = dim_time["year"].isin(fact_branches["year"])
    dim_time["has_account_table"] = dim_time["year"].isin(fact_accounts["year"])
    dim_time["has_national_profile"] = dim_time["year"].isin(fact_profile["year"])
    dim_time["break_note"] = dim_time["year"].map(BREAK_NOTES).fillna("")

    tables = {
        "dim_region": dim_region, "dim_province": dim_province.drop(columns="key"), "dim_locality": dim_locality,
        "dim_time": dim_time, "fact_branches_locality": fact_branches, "fact_branches_other_aggregate": other,
        "fact_accounts_locality": fact_accounts, "fact_branches_datagov": fact_dg,
        "fact_profile_national": fact_profile, "ind_province_year": ind_province, "ind_region_year": ind_region,
    }
    return tables


def check_model(t: dict[str, pd.DataFrame], branches: pd.DataFrame, accounts: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(check, ok, detail=""):
        rows.append({"check": check, "ok": bool(ok), "detail": str(detail)})

    add("12 régions, 75 provinces", len(t["dim_region"]) == 12 and len(t["dim_province"]) == 75)
    loc = t["dim_locality"]
    add("localités codées sans région", (loc["region_code"].isna()).sum() == 0,
        loc.loc[loc["region_code"].isna(), "locality_name_bam"].tolist())
    fb = t["fact_branches_locality"]
    tot = branches[branches["kind"] == "total"].set_index("year")
    for year, d in fb.groupby("year"):
        add(f"{year} : guichets ventilés par région = total BAM", int(d["branches"].sum()) == int(tot.loc[year, "branches"]),
            f"{int(d['branches'].sum())} vs {int(tot.loc[year, 'branches'])}")
        unm = d[d["region_code"].isna()]
        add(f"{year} : guichets sans région (petites localités non retrouvées)", unm["branches"].sum() <= 0.01 * d["branches"].sum(),
            f"{int(unm['branches'].sum())} guichets : {unm['locality'].tolist()}")
    ip = t["ind_province_year"]
    for year, d in ip.groupby("year"):
        if d["deposit_accounts"].notna().any():
            nat = accounts[(accounts["year"] == year) & (accounts["kind"] == "locality") &
                           (accounts["account_type"] == "total") & (accounts["segment"] == "total")]["n_accounts"].sum()
            add(f"{year} : comptes ventilés par province = somme des localités BAM",
                int(d["deposit_accounts"].sum()) == int(nat), f"{int(d['deposit_accounts'].sum())} vs {int(nat)}")
    dg = t["fact_branches_datagov"]
    add("data.gov.ma 2025 : toutes les agences ont une province HCP", dg[(dg["year"] == 2025)]["province_code"].notna().all())
    add("data.gov.ma 2022 : toutes les agences ont une région", dg[(dg["year"] == 2022)]["region_code"].notna().all())
    return pd.DataFrame(rows)


def save(tables: dict[str, pd.DataFrame]) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(MODEL_DIR / f"{name}.parquet", index=False)
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    for name in tables:
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_parquet('{(MODEL_DIR / name).as_posix()}.parquet')")
    con.execute("CREATE TABLE _build_info AS SELECT ?::TIMESTAMP AS built_at", [dt.datetime.now()])
    con.close()


def yoy_alerts(t: dict[str, pd.DataFrame], threshold: float = 0.25) -> pd.DataFrame:
    """Year-on-year coherence: national totals and provinces moving by more than `threshold`.

    These are not failures: each alert is to be explained (closures, reclassification,
    change of scope) before a figure is used in the analysis.
    """
    rows = []
    reg = t["ind_region_year"]
    nat = reg.groupby("year")[["branches", "deposits_kmad", "credits_kmad", "deposit_accounts_core", "deposit_accounts"]].sum(min_count=1)
    for col in nat.columns:
        s = nat[col].dropna()
        ch = s.pct_change()
        for year, v in ch.items():
            if pd.notna(v) and abs(v) > 0.05:
                rows.append({"niveau": "national", "territoire": "Maroc", "mesure": col, "year": year,
                             "valeur_n-1": s.shift(1)[year], "valeur_n": s[year], "variation": round(v, 3)})
    acc = t["fact_accounts_locality"]
    by_type = acc[acc["segment"] == "total"].groupby(["year", "account_type"])["n_accounts"].sum().unstack()
    for col in by_type.columns:
        ch = by_type[col].pct_change()
        for year, v in ch.items():
            if pd.notna(v) and abs(v) > threshold:
                rows.append({"niveau": "national", "territoire": "Maroc", "mesure": f"comptes {col}", "year": year,
                             "valeur_n-1": by_type[col].shift(1)[year], "valeur_n": by_type[col][year], "variation": round(v, 3)})
    prov = t["ind_province_year"].dropna(subset=["province_code"]).sort_values("year")
    for col in ["branches", "deposit_accounts_core"]:
        p = prov.pivot_table(index="year", columns="province_name", values=col)
        ch = p.pct_change()
        for year in ch.index:
            for name, v in ch.loc[year].items():
                if pd.notna(v) and abs(v) > threshold and p.loc[year, name] >= 10:
                    rows.append({"niveau": "province", "territoire": name, "mesure": col, "year": year,
                                 "valeur_n-1": p.shift(1).loc[year, name], "valeur_n": p.loc[year, name],
                                 "variation": round(v, 3)})
    return pd.DataFrame(rows)
