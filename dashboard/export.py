"""Export the dashboard tables: computed indicators only, tidy, one Parquet file per table.

Run after the pipeline and the phase 3 notebook (the Findex and typology results come from the
notebook's tables, so the dashboard shows exactly the figures of the note):

    python run_pipeline.py --offline
    python notebooks/build_notebook.py
    python -m dashboard.export

Output: dashboard/data/*.parquet (read by the Power BI report and the future Streamlit app) and
dashboard/geo/*.topojson. Licence: every table is a computed indicator (ratios, shares, regional or
provincial aggregates, model estimates), published under ODbL with attribution to Bank Al-Maghrib,
data.gov.ma, HCP and the World Bank. No BAM table by locality and no Findex microdata is written here.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import profile as P, territory as T
from sources.base import ROOT

from . import geo

OUT = Path(__file__).resolve().parent / "data"
PHASE3 = ROOT / "resultats" / "phase3" / "tables"
# Key figures quoted in the synthesis note: the export checks that the dashboard shows the same values.
# After a data update, run with --skip-note-check, then update the note and this file together.
NOTE_FIGURES = ROOT / "resultats" / "phase4" / "chiffres_cles_note.csv"

BRANCH_YEAR = 2025  # last December of the branches / deposits / credits table
ACCOUNT_YEAR = 2024  # last December of the deposit accounts table
LABEL_RESIDENTS = "Comptes et encours : résidents seulement (décision D4)."

# --- Metadata --------------------------------------------------------------------------------------

DATA_DATES = [
    # key, label shown on every page, last data point, source
    ("branches", "Guichets, dépôts, crédits : décembre 2025", "2025-12-31", "Bank Al-Maghrib"),
    ("accounts", "Comptes de dépôt par localité : décembre 2024", "2024-12-31", "Bank Al-Maghrib"),
    ("profile", "Taux de détention national : décembre 2025", "2025-12-31", "Bank Al-Maghrib"),
    ("findex", "Global Findex 2025 : enquête 2024 (1 014 adultes)", "2024-12-31", "Banque mondiale"),
    ("population", "Population : RGPH septembre 2024", "2024-09-01", "HCP"),
    ("datagov", "Implantation bancaire : 31 décembre 2025", "2025-12-31", "data.gov.ma"),
]

SOURCES = [
    ("Bank Al-Maghrib", "Ventilation par localités des guichets, des dépôts et des crédits par décaissement des banques",
     "Décembre 2016-2025 (2015 non publié), banques conventionnelles",
     "https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale",
     "Charte BAM de diffusion des données : indicateurs dérivés publiés avec attribution, tables brutes non redistribuées"),
    ("Bank Al-Maghrib", "Ventilation par localités des comptes de dépôt de l'ensemble des banques",
     "Décembre 2014-2024",
     "https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale",
     "Charte BAM de diffusion des données : indicateurs dérivés publiés avec attribution, tables brutes non redistribuées"),
    ("Bank Al-Maghrib", "Statistiques sur les comptes bancaires (taux de détention par sexe et âge, primo-bancarisés)",
     "2018-2025 (fiches annuelles 2020-2025)",
     "https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Statistiques-sur-les-comptes-bancaires",
     "Charte BAM de diffusion des données : valeurs citées avec attribution"),
    ("HCP", "Population légale du RGPH 2024 par région, province et commune", "Septembre 2024",
     "https://www.hcp.ma/", "Citation de la source"),
    ("Banque mondiale", "Global Findex 2025, microdonnées Maroc (MAR_2024_FINDEX_v02_M)", "Enquête 2024",
     "https://microdata.worldbank.org/index.php/catalog/7949",
     "Microdonnées non redistribuées : seuls les taux pondérés et les coefficients estimés sont publiés"),
    ("data.gov.ma", "Détail de l'implantation bancaire", "31/12/2022 et 31/12/2025",
     "https://data.gov.ma/data/fr/dataset/detail-implantation-bancaire-au-31-decembre-2022", "ODbL 1.0"),
    ("OpenStreetMap / morocco-map 1.3.0", "Contours des 12 régions et des 75 provinces et préfectures", "Découpage 2015",
     "https://github.com/yousfiSaad/morocco-map", "ODbL 1.0, © contributeurs OpenStreetMap"),
]

BREAKS = [
    # year, series, kind, description, treatment
    (2015, "Guichets, dépôts, crédits", "Absence",
     "Le tableau de décembre 2015 n'est pas publié par BAM.", "Trou dans la série ; aucune interpolation."),
    (2017, "Comptes de dépôt par localité", "Rupture",
     "Seule année où les localités de moins de 3 banques sont listées une à une : sauts artificiels dans les provinces rurales (Tata +88 %, Assa-Zag +92 %).",
     "Ne pas lire les variations provinciales 2016-2017 et 2017-2018."),
    (2021, "Guichets", "Évolution réelle",
     "Le réseau conventionnel perd 516 guichets (-8 %), avec des baisses dans 115 localités.",
     "Fermetures réelles, pas un artefact : gardé dans la série."),
    (2022, "Comptes de dépôt", "Rupture",
     "Les « autres comptes créditeurs » (folio 5) sont multipliés par 4,8 (0,9 à 4,2 millions), surtout à Casablanca.",
     "Série principale sans le folio 5 : comptes chèques, courants, épargne et à terme (décision D1)."),
    (2024, "Taux de détention national (BAM)", "Rupture",
     "BAM rapporte les titulaires à la population adulte du RGPH 2024 (26,8 M) au lieu de la projection (28,2 M).",
     "Environ 3 des 4 points de hausse de 2024 viennent du dénominateur ; taux par âge non comparables entre 2023 et 2024. Le ratio femmes/hommes n'est pas touché."),
    (None, "Tous les ratios par habitant", "Méthode",
     "Population légale du RGPH 2024 pour toutes les années (pas de population provinciale annuelle), tous âges (pas de population de 15 ans et plus par province).",
     "Ratios des années anciennes légèrement sous-estimés ; ratios par habitant et non par adulte (décision D2)."),
]


def _meta() -> dict[str, pd.DataFrame]:
    dates = pd.DataFrame(DATA_DATES, columns=["key", "label", "last_date", "source"])
    dates["last_date"] = pd.to_datetime(dates["last_date"])
    breaks = pd.DataFrame(BREAKS, columns=["year", "series", "kind", "description", "treatment"])
    breaks["year"] = breaks["year"].astype("Int64")
    breaks["year_label"] = breaks["year"].astype("string").fillna("Toutes années")
    sources = pd.DataFrame(SOURCES, columns=["producer", "dataset", "period", "url", "licence"])
    years = pd.read_parquet(T.MODEL / "dim_time.parquet").drop(columns=["break_note"])
    years["year"] = years["year"].astype(int)
    notes = (breaks.dropna(subset=["year"]).assign(note=lambda d: d["series"] + " : " + d["description"])
             .groupby("year")["note"].agg(" | ".join))
    years["break_note"] = years["year"].map(notes).fillna("")
    years["has_break"] = years["break_note"] != ""
    years["year_label"] = years["year"].astype(str) + np.where(years["has_break"], " *", "")
    return {"meta_data_dates": dates, "meta_breaks": breaks, "meta_sources": sources, "dim_year": years}


# --- Territory -------------------------------------------------------------------------------------

def _nonresident_shares(t: dict, level: str) -> pd.DataFrame:
    rows = []
    for year in sorted(t["fact_accounts_locality"]["year"].unique()):
        s = T._mre_share(t, level, int(year)).reset_index()
        s["year"] = int(year)
        rows.append(s)
    return pd.concat(rows, ignore_index=True)


def _territory_fact(t: dict, level: str) -> pd.DataFrame:
    """Year x region/province: volumes, shares of the national total and per-inhabitant ratios."""
    key = f"{level}_code"
    ind = t[f"ind_{level}_year"].copy()
    cols = {
        "branches": "branches",
        "deposits_kmad": "deposits_kmad",
        "credits_kmad": "credits_kmad",
        "deposit_accounts_core_resident": "accounts_resident",
        "deposit_accounts_core_resident_amount_kmad": "resident_deposits_kmad",
        "deposit_accounts_core": "accounts_core_all_depositors",
        "population": "population",
    }
    # Rows without a region/province (a few branches of unmatched small localities, 2016 only) have no
    # population: they would show as a blank territory in the dashboard.
    f = ind.dropna(subset=[key])[["year", key, *cols]].rename(columns=cols)
    f["year"] = f["year"].astype(int)
    f["branches_per_10k"] = f["branches"] / f["population"] * 1e4
    f["accounts_resident_per_1000"] = f["accounts_resident"] / f["population"] * 1e3
    f["resident_deposits_mad_per_inh"] = f["resident_deposits_kmad"] * 1e3 / f["population"]
    f["deposits_mad_per_inh"] = f["deposits_kmad"] * 1e3 / f["population"]
    f["credits_mad_per_inh"] = f["credits_kmad"] * 1e3 / f["population"]
    f["credit_to_deposit"] = f["credits_kmad"] / f["deposits_kmad"]
    for c in ["branches", "deposits_kmad", "credits_kmad", "accounts_resident", "population"]:
        f[f"share_{c.removesuffix('_kmad')}"] = f[c] / f.groupby("year")[c].transform("sum")
    f = f.merge(_nonresident_shares(t, level), on=["year", key], how="left")
    f["deposits_mmad"] = f["deposits_kmad"] / 1e3
    f["credits_mmad"] = f["credits_kmad"] / 1e3
    f["resident_deposits_mmad"] = f["resident_deposits_kmad"] / 1e3
    f = f.drop(columns=["deposits_kmad", "credits_kmad", "resident_deposits_kmad"])
    return f.replace([np.inf, -np.inf], np.nan).sort_values(["year", key]).reset_index(drop=True)


def _change(fact: pd.DataFrame, key: str, start: int = 2019, end: int = BRANCH_YEAR) -> pd.DataFrame:
    w = fact[fact["year"].isin([start, end])].pivot(index=key, columns="year", values="branches")
    return pd.DataFrame({f"branches_{start}": w[start], f"branches_{end}": w[end],
                         "branches_change": w[end] - w[start],
                         "branches_change_pct": (w[end] / w[start] - 1) * 100}).reset_index()


def _lorenz(snap: pd.DataFrame) -> pd.DataFrame:
    """Lorenz points of each resource against population, provinces ordered by resource per inhabitant."""
    labels = {"branches": "Guichets", "deposit_accounts_core_resident": "Comptes des résidents (2024)",
              "deposits_mmad": "Dépôts", "credits_mmad": "Crédits"}
    rows = []
    for col, label in labels.items():
        d = snap[[col, "population"]].dropna()
        d = d.assign(ratio=d[col] / d["population"]).sort_values("ratio")
        cum_pop = np.r_[0, d["population"].cumsum() / d["population"].sum()]
        cum_res = np.r_[0, d[col].cumsum() / d[col].sum()]
        rows += [{"resource": label, "point": i, "cum_population_share": p, "cum_resource_share": r}
                 for i, (p, r) in enumerate(zip(cum_pop, cum_res))]
    # Equality line (resource spread exactly like the population), the reference of every Lorenz curve.
    rows += [{"resource": "Répartition identique à la population", "point": i, "cum_population_share": v,
              "cum_resource_share": v} for i, v in enumerate([0.0, 1.0])]
    return pd.DataFrame(rows)


def territory(t: dict, iso: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    dim_r = t["dim_region"].copy()
    dim_r["urban_share"] = dim_r["population_urban"] / dim_r["population"]
    dim_r = dim_r.merge(iso["region_iso"], on="region_code")[
        ["region_code", "region_name", "iso_code", "population", "population_urban", "population_rural", "urban_share"]]
    dim_r["region_sort"] = dim_r["region_code"].astype(int)

    typ = pd.read_csv(PHASE3 / "typology_provinces_2024.csv", dtype={"province_code": str, "region_code": str})
    dim_p = t["dim_province"].copy()
    dim_p["urban_share"] = dim_p["population_urban"] / dim_p["population"]
    dim_p = (dim_p.merge(iso["province_iso"], on="province_code")
             .merge(typ[["province_code", "cluster", "type", "supplementary"]], on="province_code", how="left"))
    if dim_p["cluster"].isna().any():
        raise ValueError("some provinces have no typology group")
    dim_p = dim_p.rename(columns={"cluster": "typology_group", "type": "typology_label",
                                  "supplementary": "typology_supplementary"})
    dim_p["typology_group"] = dim_p["typology_group"].astype(int)
    dim_p = dim_p[["province_code", "province_name", "region_code", "iso_code", "population", "population_urban",
                   "population_rural", "urban_share", "typology_group", "typology_label", "typology_supplementary"]]

    fr = _territory_fact(t, "region")
    fp = _territory_fact(t, "province")

    nat = T.national_trend(t).reset_index()
    nat["year"] = nat["year"].astype(int)
    nat = nat.rename(columns={"deposit_accounts_core_resident": "accounts_resident",
                              "deposit_accounts_core": "accounts_core_all_depositors"})
    nat["branches_index_2016"] = nat["branches"] / nat.loc[nat["year"] == 2016, "branches"].iloc[0] * 100
    nat["deposits_index_2016"] = nat["deposits_bn_mad"] / nat.loc[nat["year"] == 2016, "deposits_bn_mad"].iloc[0] * 100
    nat["credits_index_2016"] = nat["credits_bn_mad"] / nat.loc[nat["year"] == 2016, "credits_bn_mad"].iloc[0] * 100

    snap_p = T.snapshot(t, "province", year=BRANCH_YEAR, accounts_year=ACCOUNT_YEAR)
    snap_r = T.snapshot(t, "region", year=BRANCH_YEAR, accounts_year=ACCOUNT_YEAR)
    conc = pd.concat([T.concentration(snap_p).assign(level="Provinces"),
                      T.concentration(snap_r).assign(level="Régions")]).reset_index()
    conc = conc.rename(columns={"ressource": "resource"})
    conc["casablanca_settat_share"] = conc["resource"].map({
        "Population": snap_r.loc[T.CASA, "share_population"],
        "Guichets": snap_r.loc[T.CASA, "share_branches"],
        "Comptes de dépôt des résidents (2024)": snap_r.loc[T.CASA, "share_deposit_accounts_core_resident"],
        "Dépôts": snap_r.loc[T.CASA, "share_deposits_mmad"],
        "Encours des comptes des résidents (2024)": snap_r.loc[T.CASA, "share_resident_deposits_mmad"],
        "Crédits": snap_r.loc[T.CASA, "share_credits_mmad"],
    })
    conc["resource_order"] = conc.groupby("level").cumcount()
    conc["resource"] = conc["resource"].replace({"Comptes de dépôt des résidents (2024)": "Comptes 2024",
                                                 "Encours des comptes des résidents (2024)": "Encours 2024"})

    typ_prof = pd.read_csv(PHASE3 / "typology_profile_2024.csv").rename(
        columns={"cluster": "typology_group", "type": "typology_label"})

    return {
        "dim_region": dim_r,
        "dim_province": dim_p,
        "fact_region_year": fr,
        "fact_province_year": fp,
        "fact_national_year": nat,
        "fact_region_branch_change": _change(fr, "region_code"),
        "fact_province_branch_change": _change(fp, "province_code"),
        "fact_concentration": conc,
        "fact_lorenz_provinces": _lorenz(snap_p),
        "fact_typology_profile": typ_prof,
    }


# --- National profile ------------------------------------------------------------------------------

def profile() -> dict[str, pd.DataFrame]:
    p = P.load()
    g = P.gender_series(p).reset_index()
    g["year"] = g["year"].astype(int)
    g = g.rename(columns={"all": "rate_all", "male": "rate_men", "female": "rate_women"})
    h = P.holders_series(p).reset_index()
    h["year"] = h["year"].astype(int)
    prof = g.merge(h, on="year", how="outer").sort_values("year")
    prof["after_break"] = prof["year"] >= P.BREAK_YEAR

    # Long form of the gender series, for line charts with a "sex" legend.
    long = prof.melt(id_vars=["year", "after_break"], value_vars=["rate_men", "rate_women"],
                     var_name="series", value_name="holding_rate_pct").dropna()
    long["sex"] = long["series"].map({"rate_men": "Hommes", "rate_women": "Femmes", "rate_all": "Ensemble"})
    long["sex_order"] = long["series"].map({"rate_men": 1, "rate_women": 2, "rate_all": 0})
    # Axis label: the break years of the BAM rate (new denominator from 2024) carry an asterisk.
    long["year_axis"] = long["year"].astype(str) + np.where(long["year"] >= P.BREAK_YEAR, " *", "")

    # Overall rate split at the 2024 break: one series per denominator, plus 2024 on the old basis.
    # The two lines are not joined, so the chart shows the break instead of a continuous rise.
    brk_rows = P.rate_break(p)
    rate = prof[["year", "rate_all"]].dropna().rename(columns={"rate_all": "holding_rate_pct"})
    rate["basis"] = np.where(rate["year"] >= P.BREAK_YEAR, "Base RGPH 2024 (depuis 2024)",
                             "Base projections HCP (jusqu'en 2023)")
    proj = brk_rows.loc[f"{P.BREAK_YEAR} (projection)", "rate_recomputed_pct"]
    rate = pd.concat([rate, pd.DataFrame([{"year": P.BREAK_YEAR, "holding_rate_pct": round(proj, 1),
                                           "basis": "2024 sur l'ancienne base"}])])
    rate["basis_order"] = rate["basis"].map({b: i for i, b in enumerate(rate["basis"].unique())})
    rate = rate.sort_values(["basis_order", "year"]).reset_index(drop=True)

    age = P.age_profile(p).rename(columns={"male": "rate_men", "female": "rate_women"})
    age["year"] = age["year"].astype(int)
    age["age_order"] = age["age_group"].str.extract(r"^(\d+)")[0].astype(int)
    age_long = age.melt(id_vars=["year", "age_group", "age_order"], value_vars=["rate_men", "rate_women"],
                        var_name="series", value_name="holding_rate_pct")
    age_long["sex"] = age_long["series"].map({"rate_men": "Hommes", "rate_women": "Femmes"})
    # Ages are not comparable across the 2024 break: the long table keeps the last year only.
    age_long = age_long[age_long["year"] == age_long["year"].max()].reset_index(drop=True)

    brk = P.rate_break(p).reset_index().rename(columns={"index": "year_label", "year": "year_label"})
    brk["year_label"] = brk["year_label"].astype(str)
    return {"fact_profile_year": prof, "fact_profile_sex_long": long, "fact_profile_age": age,
            "fact_profile_age_long": age_long, "fact_holding_rate_break": brk, "fact_holding_rate_basis": rate}


# --- Findex (estimates from the phase 3 notebook) --------------------------------------------------

def findex() -> dict[str, pd.DataFrame]:
    ame = pd.read_csv(PHASE3 / "logit_m1_ame.csv").rename(columns={"Unnamed: 0": "characteristic"})
    ame["significant"] = (ame["ci_low"] > 0) | (ame["ci_high"] < 0)
    ame["order"] = ame["ame_pts"].rank(method="first").astype(int)
    ame["significance"] = np.where(ame["significant"], "Significatif", "Non significatif (IC à 95 % contient 0)")
    groups = pd.read_csv(PHASE3 / "findex_women_out_of_workforce.csv").rename(columns={"Unnamed: 0": "group"})
    order = ["Femmes hors population active", "Femmes actives", "Hommes hors population active", "Hommes actifs"]
    groups["group_order"] = groups["group"].map({g: i for i, g in enumerate(order)})
    # Long form for a clustered bar chart: three measures per group.
    groups_long = groups.melt(id_vars=["group", "group_order", "n"],
                              value_vars=["share_adults_pct", "rate_pct", "share_unbanked_pct"],
                              var_name="measure_key", value_name="pct")
    for side in ["low", "high"]:
        groups_long[f"ci_{side}"] = [groups.set_index("group").loc[g, f"{k}_ci_{side}"]
                                     for g, k in zip(groups_long["group"], groups_long["measure_key"])]
    labels = {"share_adults_pct": "Part des adultes", "rate_pct": "Taux de détention d'un compte",
              "share_unbanked_pct": "Part des adultes sans compte"}
    groups_long["measure"] = groups_long["measure_key"].map(labels)
    groups_long["measure_order"] = groups_long["measure_key"].map({k: i for i, k in enumerate(labels)})
    reasons = pd.read_csv(PHASE3 / "findex_reasons_unbanked.csv").rename(
        columns={"raison": "reason", "all": "pct_all", "women": "pct_women", "men": "pct_men"})
    rates = pd.read_csv(PHASE3 / "findex_weighted_rates.csv", header=0)
    rates.columns = ["variable", "value", "rate_pct", "n"]
    by_act = pd.read_csv(PHASE3 / "logit_gender_by_activity.csv").rename(columns={"Unnamed: 0": "group"})
    return {"fact_findex_ame": ame, "fact_findex_groups": groups, "fact_findex_groups_long": groups_long,
            "fact_findex_reasons": reasons,
            "fact_findex_rates": rates, "fact_findex_gender_by_activity": by_act}


# --- Headline figures (the note's key numbers, recomputed) ---------------------------------------

def headlines(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    prof = tables["fact_profile_year"].set_index("year")
    nat = tables["fact_national_year"].set_index("year")
    tp = tables["fact_typology_profile"].set_index("typology_group")
    rural = tp.loc[4]
    conc = tables["fact_concentration"]
    casa = conc[conc["level"] == "Régions"].set_index("resource")["casablanca_settat_share"]
    pop = tables["dim_region"]["population"].sum()
    rows = [
        ("holding_rate", "Adultes résidents titulaires d'un compte actif", prof.loc[2025, "rate_all"], "%", "2025", "profile"),
        ("gender_gap", "Écart de détention hommes - femmes", prof.loc[2025, "gap_pts"], "points", "2025", "profile"),
        ("female_to_male", "Taux des femmes rapporté à celui des hommes", prof.loc[2025, "female_to_male"], "ratio", "2025", "profile"),
        ("first_time_women", "Part des femmes parmi les primo-bancarisés", prof.loc[2025, "first_time_women_share_pct"], "%", "2025", "profile"),
        ("branches", "Guichets des banques conventionnelles", nat.loc[BRANCH_YEAR, "branches"], "guichets", "déc. 2025", "branches"),
        ("branches_change", "Guichets fermés depuis 2019", nat.loc[BRANCH_YEAR, "branches"] - nat.loc[2019, "branches"], "guichets", "2019-2025", "branches"),
        ("branches_per_10k", "Guichets pour 10 000 habitants", nat.loc[BRANCH_YEAR, "branches"] / pop * 1e4, "pour 10 000 hab.", "déc. 2025", "branches"),
        # The typology (and the note's comparison 0.62 vs 1.49) uses December 2024.
        ("branches_per_10k_2024", "Guichets pour 10 000 habitants (année de la typologie)", nat.loc[2024, "branches"] / pop * 1e4, "pour 10 000 hab.", "déc. 2024", "branches"),
        ("accounts_resident_per_1000", "Comptes de dépôt de résidents pour 1 000 habitants", nat.loc[ACCOUNT_YEAR, "accounts_resident"] / pop * 1e3, "pour 1 000 hab.", "déc. 2024", "accounts"),
        ("rural_provinces", "Provinces rurales sous-desservies", rural["n_provinces"], "provinces", "2024", "branches"),
        ("rural_population_share", "Part de la population dans ces provinces", rural["population_share"] * 100, "%", "RGPH 2024", "population"),
        ("rural_branches_per_10k", "Guichets pour 10 000 hab. dans ces provinces", rural["branches_per_10k"], "pour 10 000 hab.", "2024", "branches"),
        ("casa_credit_share", "Part de Casablanca-Settat dans les crédits", casa["Crédits"] * 100, "%", "déc. 2025", "branches"),
        ("casa_population_share", "Part de Casablanca-Settat dans la population", casa["Population"] * 100, "%", "RGPH 2024", "population"),
    ]
    return pd.DataFrame(rows, columns=["key", "label", "value", "unit", "period", "data_date_key"])


def checks(tables: dict[str, pd.DataFrame]) -> None:
    """The dashboard must show the note's figures: fail loudly if a headline drifts.

    The expected values live in resultats/phase4/chiffres_cles_note.csv (key, value, decimals), next to
    the note that quotes them, so a data update changes one versioned file instead of this code.
    """
    h = tables["kpi_headlines"].set_index("key")["value"]
    expected = pd.read_csv(NOTE_FIGURES)
    bad = []
    for r in expected.itertuples():
        got = round(float(h[r.key]), int(r.decimals))
        if abs(got - r.value) > 1e-9:
            bad.append(f"{r.key} = {got} (la note dit {r.value})")
    if bad:
        raise ValueError("Le tableau de bord ne montre plus les chiffres de la note : " + " ; ".join(bad)
                         + ". Après une mise à jour des données, relancer avec --skip-note-check, puis mettre "
                         "à jour la note et " + NOTE_FIGURES.name + ".")


def main(check_note: bool = True) -> dict[str, pd.DataFrame]:
    t = T.load()
    iso = geo.build()
    tables = {**_meta(), **territory(t, iso), **profile(), **findex()}
    tables["kpi_headlines"] = headlines(tables)
    if check_note:
        checks(tables)
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.parquet"):
        old.unlink()
    for name, df in tables.items():
        df.to_parquet(OUT / f"{name}.parquet", index=False)
    return tables


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Export the dashboard tables.")
    ap.add_argument("--skip-note-check", action="store_true",
                    help="do not compare the headlines with the note's figures (after a data update)")
    args = ap.parse_args()
    for name, df in main(check_note=not args.skip_note_check).items():
        print(f"{name:34s} {df.shape}")
