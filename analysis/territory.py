"""Territory (supply) volet: per-capita ratios, concentration, branches vs deposits vs credits, typology.

Data: ind_region_year / ind_province_year (BAM December tables, conventional banks only), population
légale RGPH 2024 for every year (no annual provincial population; see docs/extraction.md § 5).
Branches, deposits and credits: 2016-2025 (2015 missing). Deposit accounts: 2014-2024.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from pipeline.geography import norm_key
from sources.base import PROCESSED_DIR

from .stats import concentration_gini, hhi, top_k_share, weighted_cv

MODEL = PROCESSED_DIR / "model"
CASA = "6"  # region code of Casablanca-Settat
ORIENTAL = "2"  # region code of l'Oriental
CORE = ["cheque", "current", "savings", "term"]
RESIDENT = ["mad_resident", "fx_resident"]  # per-inhabitant ratios use residents only (decision D4)


def load() -> dict[str, pd.DataFrame]:
    names = ["ind_region_year", "ind_province_year", "dim_region", "dim_province", "fact_branches_locality",
             "fact_accounts_locality", "fact_branches_other_aggregate"]
    return {n: pd.read_parquet(MODEL / f"{n}.parquet") for n in names}


def _mre_share(t: dict, level: str, year: int) -> pd.DataFrame:
    """Share of core deposit accounts held by MRE and by all non-residents (MRE + others), and non-resident share of their balances."""
    a = t["fact_accounts_locality"]
    a = a[(a["year"] == year) & a["account_type"].isin(CORE) & (a["segment"] != "total")]
    key = f"{level}_code"
    tot = a.groupby(key)["n_accounts"].sum()
    mre = a[a["segment"].isin(["mad_mre", "fx_mre"])].groupby(key)["n_accounts"].sum()
    nonres = a[~a["segment"].isin(RESIDENT)].groupby(key)["n_accounts"].sum()
    amt = a.groupby(key)["amount_kmad"].sum()
    nonres_amt = a[~a["segment"].isin(RESIDENT)].groupby(key)["amount_kmad"].sum()
    return pd.DataFrame({"mre_share_accounts": mre / tot, "nonresident_share_accounts": nonres / tot,
                         "nonresident_share_amount": nonres_amt / amt})


def snapshot(t: dict, level: str = "region", year: int = 2025, accounts_year: int = 2024) -> pd.DataFrame:
    """One row per region/province: population, volumes, shares and per-capita ratios.

    Accounts come from `accounts_year` (the account table stops in 2024).
    """
    key, name = f"{level}_code", f"{level}_name"
    ind = t[f"ind_{level}_year"]
    cur = ind[ind["year"] == year].set_index(key)
    acc = ind[ind["year"] == accounts_year].set_index(key)
    dim = t[f"dim_{level}"].set_index(key)
    out = pd.DataFrame({
        name: cur[name],
        "population": cur["population"],
        "urban_share": dim["population_urban"] / dim["population"],
        "branches": cur["branches"],
        "deposits_mmad": cur["deposits_kmad"] / 1e3,
        "credits_mmad": cur["credits_kmad"] / 1e3,
        "deposit_accounts_core": acc["deposit_accounts_core"],
        "deposit_accounts_core_resident": acc["deposit_accounts_core_resident"],
        "resident_deposits_mmad": acc["deposit_accounts_core_resident_amount_kmad"] / 1e3,
    })
    if level == "province":
        out["region_code"] = dim["region_code"]
    for col in ["population", "branches", "deposits_mmad", "credits_mmad", "deposit_accounts_core",
                "deposit_accounts_core_resident", "resident_deposits_mmad"]:
        out[f"share_{col}"] = out[col] / out[col].sum()
    out["branches_per_10k"] = out["branches"] / out["population"] * 1e4
    out["deposits_mad_per_inh"] = out["deposits_mmad"] * 1e6 / out["population"]
    out["credits_mad_per_inh"] = out["credits_mmad"] * 1e6 / out["population"]
    out["accounts_core_per_1000"] = out["deposit_accounts_core"] / out["population"] * 1e3  # incl. non-residents
    out["accounts_resident_per_1000"] = out["deposit_accounts_core_resident"] / out["population"] * 1e3
    out["resident_deposits_mad_per_inh"] = out["resident_deposits_mmad"] * 1e6 / out["population"]
    out["credit_to_deposit"] = out["credits_mmad"] / out["deposits_mmad"]
    out = out.join(_mre_share(t, level, accounts_year))
    return out


def concentration(snap: pd.DataFrame) -> pd.DataFrame:
    """Gini (vs population), HHI, top-3 share and Casablanca-Settat share, for each resource."""
    rows = []
    cols = {"population": "Population", "branches": "Guichets",
            "deposit_accounts_core_resident": "Comptes de dépôt des résidents (2024)",
            "deposits_mmad": "Dépôts", "resident_deposits_mmad": "Encours des comptes des résidents (2024)",
            "credits_mmad": "Crédits"}
    for col, label in cols.items():
        s = snap[col]
        rows.append({
            "ressource": label,
            "gini_vs_population": np.nan if col == "population" else concentration_gini(s, snap["population"]),
            "hhi": hhi(s),
            "top3_share": top_k_share(s, 3),
            "max_share": s.max() / s.sum(),
            "cv_per_capita": np.nan if col == "population" else weighted_cv(s / snap["population"], snap["population"]),
        })
    return pd.DataFrame(rows).set_index("ressource")


def elasticity(snap: pd.DataFrame, col: str) -> dict:
    """OLS of log(resource) on log(population), across units: slope 1 = proportional to population."""
    d = snap[[col, "population"]].dropna()
    d = d[d[col] > 0]
    X = sm.add_constant(np.log(d["population"]))
    res = sm.OLS(np.log(d[col]), X).fit(cov_type="HC1")
    lo, hi = res.conf_int().loc["population"]
    return {"variable": col, "slope": res.params["population"], "ci_low": lo, "ci_high": hi,
            "r2": res.rsquared, "n": int(res.nobs)}


def national_trend(t: dict) -> pd.DataFrame:
    """National branches, deposits, credits and core accounts by year (population fixed at RGPH 2024)."""
    r = t["ind_region_year"]
    pop = t["dim_region"]["population"].sum()
    g = r.groupby("year").agg(branches=("branches", "sum"), deposits_kmad=("deposits_kmad", "sum"),
                              credits_kmad=("credits_kmad", "sum"),
                              deposit_accounts_core=("deposit_accounts_core", "sum"),
                              deposit_accounts_core_resident=("deposit_accounts_core_resident", "sum"))
    other = t["fact_branches_other_aggregate"].set_index("year")
    g["deposits_kmad"] = g["deposits_kmad"] + other["deposits_kmad"].reindex(g.index).fillna(0)
    g["credits_kmad"] = g["credits_kmad"] + other["credits_kmad"].reindex(g.index).fillna(0)
    g = g.replace(0, np.nan)
    g["branches_per_10k"] = g["branches"] / pop * 1e4
    g["deposits_bn_mad"] = g["deposits_kmad"] / 1e6
    g["credits_bn_mad"] = g["credits_kmad"] / 1e6
    g["accounts_core_per_1000"] = g["deposit_accounts_core"] / pop * 1e3
    g["accounts_resident_per_1000"] = g["deposit_accounts_core_resident"] / pop * 1e3
    return g.drop(columns=["deposits_kmad", "credits_kmad"])


def city_ratios(t: dict, year: int = 2025, min_branches: int = 30) -> pd.DataFrame:
    """Branches per 10,000 inhabitants in the largest cities.

    A BAM locality is matched to the HCP 'Commune de <name>' of the same province (commune population
    includes its arrondissements). Only localities with >= `min_branches` branches, and only exact name
    matches, are kept: the BAM locality and the HCP commune may not cover exactly the same area.
    Volumes are not shown (locality-level BAM table, not for publication); only the ratio is.
    """
    hcp = pd.read_parquet(PROCESSED_DIR / "hcp_population_legale_2024.parquet")
    com = hcp[(hcp["level"] == "commune") & (hcp["milieu"] == "total") & hcp["unit"].str.match(r"^(Commune|Municipalité) ")]
    com = com.assign(key=com["unit"].str.replace(r"^(Commune|Municipalité) (de |d')", "", regex=True).map(norm_key),
                     pcode=com["geo_code"].astype(str))
    f = t["fact_branches_locality"]
    f = f[(f["year"] == year) & (f["kind"] == "locality") & (f["branches"] >= min_branches)].copy()
    f["key"] = f["locality"].map(norm_key)
    rows = []
    for _, r in f.iterrows():
        m = com[(com["key"] == r["key"]) & com["pcode"].str.startswith(str(r["province_code"]))]
        if len(m) == 1:
            pop = m["population"].iloc[0]
            rows.append({"city": r["locality"].title(), "province_code": r["province_code"],
                         "population_commune": pop, "branches_per_10k": r["branches"] / pop * 1e4,
                         "deposits_mad_per_inh": r["deposits_kmad"] * 1e3 / pop})
    return pd.DataFrame(rows).sort_values("branches_per_10k", ascending=False).reset_index(drop=True)


# --- Typology -------------------------------------------------------------------------------------

# Accounts and deposits: residents only (decision D4), since the denominator is the resident population.
TYPOLOGY_FEATURES = ["branches_per_10k", "resident_deposits_mad_per_inh", "credits_mad_per_inh",
                     "accounts_resident_per_1000", "urban_share"]


def typology_matrix(t: dict, year: int = 2024) -> pd.DataFrame:
    """Province features for clustering, all from the same year (2024: last year with accounts)."""
    s = snapshot(t, "province", year=year, accounts_year=year)
    X = s[["province_name", "region_code", "population"] + TYPOLOGY_FEATURES].dropna()
    # Monetary ratios are very skewed (Casablanca): log scale before standardising.
    for c in ["resident_deposits_mad_per_inh", "credits_mad_per_inh"]:
        X[f"log_{c}"] = np.log(X[c])
    return X


def _feature_cols() -> list[str]:
    return ["branches_per_10k", "log_resident_deposits_mad_per_inh", "log_credits_mad_per_inh",
            "accounts_resident_per_1000", "urban_share"]


def choose_k(X: pd.DataFrame, ks=range(2, 8), seed: int = 0, reps: int = 200) -> pd.DataFrame:
    """Silhouette (k-means), inertia, smallest cluster size, k-means vs Ward agreement (ARI) and bootstrap stability.

    Stability: k-means is refitted on `reps` bootstrap resamples of the provinces; each refit labels all
    provinces and is compared (ARI) with the full-sample partition. Median and first quartile are reported.
    The k-means/Ward ARI measures agreement between two methods, not stability: kept for information.
    """
    Z = StandardScaler().fit_transform(X[_feature_cols()])
    rng = np.random.default_rng(seed)
    rows = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=50, random_state=seed).fit(Z)
        ward = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(Z)
        boot = []
        for b in range(reps):
            idx = rng.integers(0, len(Z), len(Z))
            kb = KMeans(n_clusters=k, n_init=10, random_state=b).fit(Z[idx])
            boot.append(adjusted_rand_score(km.labels_, kb.predict(Z)))
        rows.append({"k": k, "silhouette": silhouette_score(Z, km.labels_), "inertia": km.inertia_,
                     "min_cluster_size": int(np.bincount(km.labels_).min()),
                     "ari_kmeans_ward": adjusted_rand_score(km.labels_, ward),
                     "bootstrap_ari_median": float(np.median(boot)),
                     "bootstrap_ari_q1": float(np.percentile(boot, 25))})
    return pd.DataFrame(rows).set_index("k")


def fit_typology(X: pd.DataFrame, k: int, seed: int = 0) -> pd.DataFrame:
    """k-means labels, renumbered so that cluster 1 has the highest branch density."""
    Z = StandardScaler().fit_transform(X[_feature_cols()])
    lab = KMeans(n_clusters=k, n_init=50, random_state=seed).fit_predict(Z)
    out = X.copy()
    out["cluster"] = lab
    order = out.groupby("cluster")["branches_per_10k"].mean().sort_values(ascending=False).index
    out["cluster"] = out["cluster"].map({c: i + 1 for i, c in enumerate(order)})
    return out


SUPPLEMENTARY_FEATURES = ["branches_per_10k", "urban_share"]


def assign_supplementary(t: dict, typ: pd.DataFrame, year: int = 2024) -> pd.DataFrame:
    """Attach the provinces left out of the clustering (no deposits, credits or accounts of their own) to a group.

    Aousserd and Moulay Yacoub only have localities with fewer than 3 banks: BAM puts their deposits, credits
    and accounts in the "Autres localités" aggregate, so they cannot enter the k-means. Leaving them out would
    drop the least-equipped province of the country (Moulay Yacoub). They are treated as supplementary units:
    on the two features they do have (branches per 10,000 inhabitants, urban share), standardised with the
    clustered provinces' mean and standard deviation, each joins the group with the nearest centroid. They do
    not move the centroids. Returns all provinces, with `supplementary` = True for these.
    """
    s = snapshot(t, "province", year=year, accounts_year=year)
    extra = s.loc[~s.index.isin(typ.index), ["province_name", "region_code", "population"] + TYPOLOGY_FEATURES].copy()
    extra = extra.dropna(subset=SUPPLEMENTARY_FEATURES)
    mu, sd = typ[SUPPLEMENTARY_FEATURES].mean(), typ[SUPPLEMENTARY_FEATURES].std(ddof=0)
    z = (typ[SUPPLEMENTARY_FEATURES] - mu) / sd
    centroids = z.groupby(typ["cluster"]).mean()
    ze = (extra[SUPPLEMENTARY_FEATURES] - mu) / sd
    dist = ((ze.to_numpy()[:, None, :] - centroids.to_numpy()[None, :, :]) ** 2).sum(axis=2)
    extra["cluster"] = centroids.index[dist.argmin(axis=1)]
    out = pd.concat([typ.assign(supplementary=False), extra.assign(supplementary=True)])
    return out


def typology_profile(typ: pd.DataFrame) -> pd.DataFrame:
    """Population-weighted means of the raw features by cluster, with size and population share.

    A feature missing for a supplementary province (accounts, deposits, credits) is averaged over the
    provinces that have it; branches per inhabitant and urban share cover every province of the group.
    """
    def agg(g):
        d = {}
        for c in TYPOLOGY_FEATURES:
            m = g[c].notna()
            d[c] = np.average(g.loc[m, c], weights=g.loc[m, "population"])
        w = g["population"]
        d.update(n_provinces=len(g), n_supplementary=int(g.get("supplementary", pd.Series(False, index=g.index)).sum()),
                 population=w.sum(), population_share=w.sum() / typ["population"].sum(),
                 examples=", ".join(g.sort_values("population", ascending=False)["province_name"].head(4)))
        return pd.Series(d)
    return typ.groupby("cluster").apply(agg, include_groups=False)
