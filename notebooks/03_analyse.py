# %% [markdown]
# # Phase 3 : analyse de l'inclusion financière au Maroc
#
# **Question client.** Où l'accès aux services bancaires reste-t-il le plus faible au Maroc, et quels publics (femmes, jeunes, territoires) restent en retrait de la progression de la bancarisation ?
#
# **Trois volets.**
# 1. **Territoire (offre)** : guichets, dépôts, crédits et comptes rapportés à la population, concentration, typologie des provinces.
# 2. **Profil national** : taux de détention par sexe et par âge, écart de genre, primo-bancarisés (2018-2025).
# 3. **Déterminants (demande)** : régression logistique pondérée sur les microdonnées Global Findex 2025.
#
# **Hypothèses testées (cadrage phase 0).**
# - H1 : l'accès physique (guichets par habitant) est très inégal entre régions et ne suit pas la population.
# - H2 : les dépôts et surtout les crédits sont beaucoup plus concentrés que les guichets (Casablanca-Settat).
# - H3 : l'écart hommes/femmes se réduit mais reste supérieur à 20 points.
# - H4 : à caractéristiques égales (âge, éducation, revenu), le genre reste un déterminant significatif de la détention de compte.
#
# **À garder en tête pour toute lecture** (détail dans `docs/extraction.md` § 5 et `docs/decisions.md`) :
# - Guichets, dépôts et crédits : banques conventionnelles seulement (5 331 guichets en 2025, hors 210 guichets de banques participatives), décembre de chaque année, **2015 absent**.
# - Comptes de dépôt : série principale `deposit_accounts_core` (chèques, courants, épargne, terme ; décision D1), **dernière année 2024**. Ce sont des comptes rattachés à la localité du guichet, pas des personnes rattachées à leur domicile.
# - Ratios par habitant des comptes et de leurs encours : **résidents seulement** (décision D4). Les comptes des MRE et des autres non-résidents sont exclus du numérateur, puisque le dénominateur est la population résidente. Les dépôts du tableau des guichets (2016-2025) ne sont pas ventilés par résidence : ils servent aux parts et à la concentration, pas aux ratios par habitant de la typologie.
# - Dénominateur : population légale RGPH 2024 (tous âges) pour toutes les années (décision D2) ; pas de ratio par adulte.
# - Profil national BAM : **rupture 2024** (dénominateur RGPH 2024, 26,8 M d'adultes, au lieu de la projection HCP, 28,2 M pour 2024).
# - **Erreur écologique** : les volets 1 et 2 décrivent des territoires et des agrégats, pas des individus. Seul le volet 3 parle des individus, et il mesure des associations, pas des causes.
#
# Ce notebook n'affiche que des agrégats publiables (régions, provinces, séries nationales, coefficients). Aucune table BAM par localité ni microdonnée Findex n'est imprimée.

# %%
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from analysis import territory as T, profile as P, determinants as D, plots
from analysis.plots import BLUE, ORANGE, AQUA, YELLOW, GRAY, INK2, MEN, WOMEN
from sources.base import ROOT

plots.setup()
pd.set_option("display.float_format", lambda v: f"{v:,.2f}")
pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 200)
TABLES = ROOT / "resultats" / "phase3" / "tables"
TABLES.mkdir(parents=True, exist_ok=True)
SRC_BAM = "Source : Bank Al-Maghrib, ventilation par localités (déc.), banques conventionnelles ; HCP, RGPH 2024. Calculs de l'auteur."

t = T.load()

# %% [markdown]
# ## 1. Volet territoire (offre)
#
# ### 1.1 Photographie régionale 2025
# Guichets, dépôts et crédits : décembre 2025. Comptes de dépôt : décembre 2024 (dernière année publiée). `accounts_resident_per_1000` et `resident_deposits_mad_per_inh` : comptes des résidents et leurs encours (décision D4). `accounts_core_per_1000` (tous déposants) est gardé pour comparaison. `mre_share_accounts` = part des comptes détenus par des Marocains résidant à l'étranger ; `nonresident_share_*` = MRE et autres non-résidents, en nombre de comptes et en encours.

# %%
reg = T.snapshot(t, "region", year=2025, accounts_year=2024)
cols = ["region_name", "population", "urban_share", "branches", "branches_per_10k", "accounts_resident_per_1000",
        "accounts_core_per_1000", "resident_deposits_mad_per_inh", "deposits_mad_per_inh", "credits_mad_per_inh",
        "credit_to_deposit", "mre_share_accounts", "nonresident_share_accounts", "nonresident_share_amount"]
reg_view = reg[cols].sort_values("branches_per_10k", ascending=False)
reg_view.to_csv(TABLES / "region_snapshot_2025.csv")
national = pd.Series({
    "branches_per_10k": reg["branches"].sum() / reg["population"].sum() * 1e4,
    "accounts_resident_per_1000": reg["deposit_accounts_core_resident"].sum() / reg["population"].sum() * 1e3,
    "accounts_core_per_1000": reg["deposit_accounts_core"].sum() / reg["population"].sum() * 1e3,
    "resident_deposits_mad_per_inh": reg["resident_deposits_mmad"].sum() * 1e6 / reg["population"].sum(),
    "deposits_mad_per_inh": reg["deposits_mmad"].sum() * 1e6 / reg["population"].sum(),
    "credits_mad_per_inh": reg["credits_mmad"].sum() * 1e6 / reg["population"].sum(),
})
print("Moyennes nationales :\n", national.round(2).to_string())
reg_view

# %%
fig, ax = plt.subplots(figsize=(8, 4.8))
d = reg.sort_values("branches_per_10k")
colors = [ORANGE if v < national["branches_per_10k"] * 0.8 else BLUE for v in d["branches_per_10k"]]
ax.barh(d["region_name"], d["branches_per_10k"], color=colors, height=0.6)
ax.axvline(national["branches_per_10k"], color=INK2, lw=1, ls="--")
ax.text(national["branches_per_10k"] + 0.02, len(d) - 0.4, f"Maroc : {national['branches_per_10k']:.2f}", color=INK2, fontsize=9)
for y, v in enumerate(d["branches_per_10k"]):
    ax.text(v + 0.02, y, f"{v:.2f}", va="center", fontsize=8.5, color=INK2,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.set_xlabel("Guichets bancaires pour 10 000 habitants (déc. 2025)")
ax.set_title("Drâa-Tafilalet et Marrakech-Safi ont deux fois moins de guichets\npar habitant que l'Oriental et Casablanca-Settat")
ax.grid(axis="y", visible=False)
plots.source_note(ax, SRC_BAM + " En orange : moins de 80 % de la moyenne.")
plots.save(fig, "fig1_guichets_par_region")
plt.show()

# %% [markdown]
# ### 1.2 Concentration : guichets vs comptes vs dépôts vs crédits (H1, H2)
#
# Indicateurs, pour chaque ressource :
# - **Gini rapporté à la population** (courbe de Lorenz : unités triées par ressource par habitant) : 0 si chaque territoire a la même quantité par habitant ;
# - **HHI** (0-10 000) et **part des 3 premiers** territoires, à comparer à ceux de la population elle-même ;
# - **coefficient de variation** du ratio par habitant, pondéré par la population.

# %%
prov = T.snapshot(t, "province", year=2025, accounts_year=2024)
conc_reg = T.concentration(reg)
conc_prov = T.concentration(prov)
conc_reg.to_csv(TABLES / "concentration_regions_2025.csv")
conc_prov.to_csv(TABLES / "concentration_provinces_2025.csv")
print("12 régions"); display(conc_reg)
print("75 provinces et préfectures (dépôts et crédits : 73, voir note)"); display(conc_prov)
casa = reg.loc[T.CASA, ["share_population", "share_branches", "share_deposit_accounts_core", "share_deposits_mmad", "share_credits_mmad"]]
print("Part de Casablanca-Settat :\n", (casa * 100).round(1).to_string())

# %% [markdown]
# Note : Aousserd et Moulay Yacoub n'ont que des localités de moins de 3 banques ; leurs dépôts et crédits sont dans l'agrégat « Autres localités » de BAM (1 % des dépôts, 0,15 % des crédits), non ventilé.

# %%
fig, ax = plt.subplots(figsize=(6.2, 5.6))
for col, label, color in [("branches", "Guichets", BLUE), ("deposits_mmad", "Dépôts", AQUA), ("credits_mmad", "Crédits", ORANGE)]:
    s = prov[[col, "population"]].dropna()
    s = s.assign(r=s[col] / s["population"]).sort_values("r")
    x = np.r_[0, s["population"].cumsum() / s["population"].sum()]
    y = np.r_[0, s[col].cumsum() / s[col].sum()]
    g = conc_prov.loc[{"branches": "Guichets", "deposits_mmad": "Dépôts", "credits_mmad": "Crédits"}[col], "gini_vs_population"]
    ax.plot(x * 100, y * 100, color=color, label=f"{label} (Gini {g:.2f})")
ax.plot([0, 100], [0, 100], color=GRAY, lw=1, ls="--", label="Répartition identique à la population")
ax.set_xlabel("Part cumulée de la population (provinces triées par ressource par habitant), %")
ax.set_ylabel("Part cumulée de la ressource, %")
ax.set_title("Les guichets suivent à peu près la population ;\nles crédits, beaucoup moins")
ax.legend(loc="upper left")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
plots.source_note(ax, SRC_BAM + " 2025 ; 75 provinces (73 pour dépôts et crédits).")
plots.save(fig, "fig2_lorenz_provinces")
plt.show()

# %% [markdown]
# ### 1.3 Les guichets suivent-ils la population ? (H1)
# Régression log-log entre provinces : log(ressource) = a + b·log(population). Une pente b = 1 signifie que la ressource croît proportionnellement à la population ; b > 1, qu'elle se concentre dans les provinces les plus peuplées. Erreurs-types robustes (HC1).

# %%
# Accounts: residents only (decision D4), like every other per-inhabitant account figure.
elas = pd.DataFrame([T.elasticity(prov, c) for c in ["branches", "deposit_accounts_core_resident", "deposits_mmad", "credits_mmad"]]).set_index("variable")
elas.to_csv(TABLES / "elasticity_population_provinces.csv")
display(elas)
p_ok = prov.dropna(subset=["branches_per_10k"])
print(f"Corrélation guichets/10 000 hab. et part urbaine (provinces) : {np.corrcoef(p_ok['branches_per_10k'], p_ok['urban_share'])[0, 1]:.2f}")
print(f"Guichets/10 000 hab. par province : min {p_ok['branches_per_10k'].min():.2f}, médiane {p_ok['branches_per_10k'].median():.2f}, max {p_ok['branches_per_10k'].max():.2f}")
low = p_ok[p_ok["branches_per_10k"] < 0.5]
print(f"{len(low)} provinces sous 0,5 guichet pour 10 000 hab., {low['population'].sum() / 1e6:.2f} M d'habitants : {', '.join(low.sort_values('branches_per_10k')['province_name'])}")

# %% [markdown]
# ### 1.4 L'Oriental : beaucoup de guichets, une épargne en bonne partie non résidente, peu de crédits
# Les ratios par habitant ne comptent que les résidents (D4). La part des non-résidents (MRE surtout) est montrée à part, en nombre de comptes et en encours : c'est elle qui fait de l'Oriental une région de collecte. C'est une lecture d'agrégats : elle ne dit rien d'un client donné.

# %%
display(reg[["region_name", "branches_per_10k", "accounts_resident_per_1000", "accounts_core_per_1000", "resident_deposits_mad_per_inh",
             "credit_to_deposit", "mre_share_accounts", "nonresident_share_amount"]]
        .sort_values("mre_share_accounts", ascending=False))
for col in ["accounts_core_per_1000", "accounts_resident_per_1000", "deposits_mad_per_inh", "resident_deposits_mad_per_inh"]:
    rk = reg[col].rank(ascending=False).astype(int)
    print(f"Rang de l'Oriental, {col} : {rk[T.ORIENTAL]} sur 12")
print(f"Corrélation entre régions, part MRE des comptes et guichets/10 000 hab. : {reg['mre_share_accounts'].corr(reg['branches_per_10k']):.2f} (n = 12, indicatif)")

# %% [markdown]
# ### 1.5 Évolution 2016-2025 : un réseau qui se contracte pendant que les dépôts croissent
# Population fixée au RGPH 2024 pour toutes les années : la baisse des guichets par habitant est donc **sous-estimée** pour les années anciennes (la population a augmenté entre 2016 et 2024). 2015 manque. La baisse de 2021 (-516 guichets) est réelle (115 localités en baisse), pas un artefact d'extraction.

# %%
nat = T.national_trend(t)
nat.to_csv(TABLES / "national_trend.csv")
display(nat)
peak = nat["branches"].idxmax()
print(f"Guichets : pic {nat['branches'].max():,.0f} en {peak}, {nat.loc[2025, 'branches']:,.0f} en 2025 ({nat.loc[2025, 'branches'] / nat['branches'].max() - 1:+.1%})")
print(f"Dépôts 2019 -> 2025 : {nat.loc[2025, 'deposits_bn_mad'] / nat.loc[2019, 'deposits_bn_mad'] - 1:+.1%} (nominal)")
dg = pd.read_parquet(T.MODEL / "fact_branches_datagov.parquet")
print("Guichets data.gov.ma par catégorie (ODbL) :\n", dg.groupby(["year", "category"])["branches"].sum().to_string())

# %%
r_year = t["ind_region_year"]
chg = (r_year[r_year["year"].isin([2019, 2025])].pivot(index="region_name", columns="year", values="branches"))
chg["change_pct"] = (chg[2025] / chg[2019] - 1) * 100
chg = chg.sort_values("change_pct")
chg.to_csv(TABLES / "branches_change_2019_2025_region.csv")
chg

# %%
fig, ax = plt.subplots(figsize=(8, 4.2))
idx = nat.loc[2016:2025, ["branches", "deposits_bn_mad", "credits_bn_mad"]]
idx = idx / idx.loc[2016] * 100
for c, label, color in [("deposits_bn_mad", "Dépôts (nominal)", AQUA), ("credits_bn_mad", "Crédits (nominal)", ORANGE), ("branches", "Guichets", BLUE)]:
    ax.plot(idx.index, idx[c], color=color, marker="o", ms=4)
    ax.text(2025.15, idx.loc[2025, c], f"{label} {idx.loc[2025, c]:.0f}", va="center", fontsize=9, color=INK2)
ax.axvspan(2014.6, 2015.4, color="#eeeeee")
ax.axvline(2015.5, color=GRAY, lw=0.8, ls=":")
ax.set_xlim(2015.6, 2027.2)
ax.set_xticks(range(2016, 2026))
ax.set_ylabel("Indice base 100 en 2016")
ax.set_title("Depuis 2019, les banques ont fermé un guichet sur six\nalors que les dépôts ont progressé de 44 %")
plots.source_note(ax, "Source : Bank Al-Maghrib (déc., banques conventionnelles ; 2015 absent). Calculs de l'auteur.")
plots.save(fig, "fig3_tendance_reseau")
plt.show()

# %% [markdown]
# ### 1.6 Les villes
# Rapprochement exact « localité BAM » = « commune HCP » de même nom dans la même province, pour les localités de 30 guichets ou plus. Les contours peuvent différer (une localité BAM peut déborder sur des communes voisines) : ordres de grandeur seulement. Seul le ratio est publié, arrondi au dixième et sans la population de la commune : avec les deux, le nombre de guichets BAM de la localité se recalculerait exactement (tables par localité non redistribuées).

# %%
cities = T.city_ratios(t, 2025)[["city", "branches_per_10k"]]
cities.assign(branches_per_10k=cities["branches_per_10k"].round(1)).to_csv(TABLES / "city_branches_per_10k_2025.csv", index=False)
print(f"{len(cities)} villes rapprochées. Ratio médian : {cities['branches_per_10k'].median():.2f} (Maroc : {national['branches_per_10k']:.2f})")
cities

# %% [markdown]
# ### 1.7 Typologie des provinces (clustering)
# - **Unité** : les 73 provinces qui ont dépôts et crédits ventilés, en **2024** (dernière année où les comptes existent, pour que toutes les variables soient de la même année). Aousserd et Moulay Yacoub n'ont que des localités de moins de 3 banques : leurs dépôts, crédits et comptes sont dans l'agrégat BAM « Autres localités ». Elles sont rattachées ensuite comme **unités supplémentaires** (groupe au centre le plus proche sur les deux variables qu'elles ont : guichets par habitant et part urbaine), sans déplacer les centres. Sans cela, la province la moins équipée du pays (Moulay Yacoub) sortirait de l'analyse.
# - **Variables** (standardisées) : guichets pour 10 000 hab., log de l'encours des comptes des résidents par habitant et log des crédits par habitant (très asymétriques), comptes de dépôt des résidents pour 1 000 hab., part de population urbaine. Comptes et encours : résidents seulement (décision D4) ; les crédits ne sont pas ventilés par résidence.
# - **Choix de k** : silhouette (k-means), coude de l'inertie, taille du plus petit groupe et **stabilité par bootstrap** (k-means refait sur 200 rééchantillonnages des provinces, accord avec la partition complète mesuré par l'indice de Rand ajusté). L'accord k-means/Ward est gardé pour information : il compare deux méthodes, il ne mesure pas la stabilité.

# %%
X = T.typology_matrix(t, 2024)
k_table = T.choose_k(X)
k_table.to_csv(TABLES / "typology_choose_k.csv")
k_table

# %% [markdown]
# **Choix k = 4.** Avec les variables résidentes (décision D4), k = 4 est la partition la plus régulièrement stable au bootstrap : ARI médian 0,76 et premier quartile 0,63, contre 0,62 et 0,43 pour k = 3. k = 2 a le même ARI médian (0,76) mais très dispersé (premier quartile 0,22) : la coupure en deux groupes change d'un échantillon à l'autre. L'inertie baisse de 191 à 114 (k = 3), 77 (k = 4), puis 64 (k = 5). L'accord k-means/Ward est meilleur à k = 3 (0,80) qu'à k = 4 (0,58) ; il compare deux méthodes et n'est pas un critère de stabilité. Le groupe 1 (Casablanca, Rabat) ne compte que deux préfectures : ce sont des points extrêmes que toute méthode isole.
#
# **Lecture.** Les groupes sont des niveaux successifs d'un même gradient bancarisation-urbanisation (les profils moyens sont ordonnés sur toutes les variables), plus que des profils qualitativement différents.
#
# **Attention aux provinces périurbaines.** Médiouna (groupe 4), Nouaceur ou Moulay Yacoub paraissent mal desservies parce que leurs habitants utilisent les guichets de la ville voisine (Casablanca, Fès), comptés dans la préfecture de la ville. C'est une limite du découpage administratif, pas un désert bancaire.

# %%
K = 4
typ = T.fit_typology(X, K)
typ = T.assign_supplementary(t, typ)  # + Aousserd, Moulay Yacoub (unités supplémentaires)
print("Unités supplémentaires :", typ.loc[typ["supplementary"], ["province_name", "branches_per_10k", "urban_share", "cluster"]].to_string())
prof = T.typology_profile(typ)
labels = {1: "Métropoles financières", 2: "Pôles urbains bien desservis", 3: "Provinces intermédiaires", 4: "Provinces rurales sous-desservies"}
prof.insert(0, "type", prof.index.map(labels))
prof.to_csv(TABLES / "typology_profile_2024.csv")
typ.assign(type=typ["cluster"].map(labels))[["province_name", "region_code", "cluster", "type", "supplementary"]].to_csv(TABLES / "typology_provinces_2024.csv")
display(prof)
for c in range(1, K + 1):
    print(f"{c}. {labels[c]} : {', '.join(sorted(typ.loc[typ['cluster'] == c, 'province_name']))}")

# %%
regions = t["dim_region"].set_index("region_code")["region_name"]
mix = pd.crosstab(typ["region_code"].map(regions), typ["cluster"].map(labels), values=typ["population"], aggfunc="sum", normalize="index") * 100
mix.round(0)

# %% [markdown]
# **Où le réseau s'est-il contracté ?** Variation des guichets entre décembre 2019 et décembre 2025, par groupe de la typologie et par province. En volume, les fermetures se concentrent dans les métropoles et les pôles urbains ; en proportion, les provinces rurales perdent moins, mais plusieurs d'entre elles font partie des plus fortes baisses du pays.

# %%
ip = t["ind_province_year"].dropna(subset=["province_code"])
bw = ip[ip["year"].isin([2019, 2025])].pivot(index="province_code", columns="year", values="branches")
bw = bw.join(typ["cluster"]).join(t["dim_province"].set_index("province_code")["province_name"])
by_group = bw.groupby("cluster")[[2019, 2025]].sum()
by_group["change"] = by_group[2025] - by_group[2019]
by_group["change_pct"] = by_group["change"] / by_group[2019] * 100
by_group["share_of_closures_pct"] = by_group["change"] / by_group["change"].sum() * 100
by_group.insert(0, "type", by_group.index.map(labels))
by_group.to_csv(TABLES / "branches_change_2019_2025_typology.csv")
display(by_group)
bw["change_pct"] = (bw[2025] / bw[2019] - 1) * 100
top = bw[bw[2019] >= 20].sort_values("change_pct").head(8)
top.assign(type=top["cluster"].map(labels))[["province_name", 2019, 2025, "change_pct", "type"]].to_csv(
    TABLES / "branches_change_2019_2025_largest_drops.csv")
display(top)
reg_dens = t["ind_region_year"].query("year == 2019").set_index("region_code")["branches_per_10k"]
reg_chg = chg.set_index(t["dim_region"].set_index("region_name").loc[chg.index, "region_code"])["change_pct"]
print(f"Corrélation de rang entre régions, densité 2019 et variation 2019-2025 : {reg_dens.rank().corr(reg_chg.rank()):.2f}")

# %% [markdown]
# **Groupe rural sans les provinces périurbaines.** Médiouna et Moulay Yacoub sont dans le groupe 4 mais leurs habitants utilisent les guichets de Casablanca et de Fès. Les ratios du groupe sont recalculés sans elles, pour la cible de la recommandation 1.

# %%
PERIURBAN = ["Médiouna", "Moulay Yacoub"]
g4 = typ[(typ["cluster"] == 4) & ~typ["province_name"].isin(PERIURBAN)]
core4 = T.typology_profile(g4.assign(cluster=4)).iloc[0]
core4["population_share"] = g4["population"].sum() / typ["population"].sum()
pd.DataFrame([core4]).to_csv(TABLES / "rural_group_without_periurban_2024.csv", index=False)
print(f"Groupe 4 sans {', '.join(PERIURBAN)} : {len(g4)} provinces, {g4['population'].sum() / 1e6:.1f} M d'habitants "
      f"({core4['population_share'] * 100:.0f} %), {core4['branches_per_10k']:.2f} guichet pour 10 000 hab., "
      f"{core4['accounts_resident_per_1000']:.0f} comptes de résidents pour 1 000 hab.")

# %%
fig, ax = plt.subplots(figsize=(7.5, 5.2))
colors = {1: INK2, 2: BLUE, 3: AQUA, 4: ORANGE}
markers = {1: "D", 2: "o", 3: "s", 4: "^"}
for c in range(1, K + 1):
    s = typ[(typ["cluster"] == c) & ~typ["supplementary"]]
    ax.scatter(s["branches_per_10k"], s["accounts_resident_per_1000"], s=np.sqrt(s["population"]) / 6, color=colors[c],
               marker=markers[c], alpha=0.8, edgecolor="white", linewidth=0.8, label=labels[c])
for _, r in typ[~typ["supplementary"] & (typ["cluster"].isin([1]) | (typ["branches_per_10k"] < 0.45))].iterrows():
    ax.annotate(r["province_name"], (r["branches_per_10k"], r["accounts_resident_per_1000"]), fontsize=7.5, color=INK2,
                xytext=(4, 3), textcoords="offset points")
ax.set_xlabel("Guichets pour 10 000 habitants (2024)")
ax.set_ylabel("Comptes de dépôt des résidents pour 1 000 habitants (2024)")
c4 = prof.loc[4]
nat24 = nat.loc[2024, "branches_per_10k"]
ratio_txt = f"{nat24 / c4['branches_per_10k']:.1f}".replace(".", ",")
ax.set_title(f"{c4['population_share'] * 100:.0f} % de la population vit dans des provinces rurales\n"
             f"qui ont {ratio_txt} fois moins de guichets par habitant que la moyenne")
ax.legend(loc="lower right", fontsize=8.5, markerscale=0.6)
plots.source_note(ax, "Source : Bank Al-Maghrib (déc. 2024), HCP RGPH 2024. k-means sur 5 variables standardisées (comptes et encours : résidents), 73 provinces ;\nAousserd et Moulay Yacoub (sans comptes ventilés) rattachées ensuite, non représentées. Taille = population.")
plots.save(fig, "fig4_typologie_provinces")
plt.show()

# %% [markdown]
# ## 2. Volet profil national (genre, âge)
# Source : fiches annuelles BAM « Statistiques sur les comptes bancaires » (valeurs du texte ou étiquettes de graphiques, origine tracée dans `fact_profile_national`). Taux de détention = personnes physiques résidentes titulaires d'au moins un compte **actif** / population adulte résidente (15 ans et plus), définition BAM (fiches 2022-2025, p. 2). Le numérateur n'est donc pas le nombre de titulaires de la page 1 (tous comptes, actifs ou non). **Rupture 2024** : dénominateur RGPH 2024 (26,8 M d'adultes) au lieu de la projection HCP pour 2024 (28,2 M). Le taux 2023 utilisait la projection 2023 (27,8 M).

# %% [markdown]
# **Contrôle du taux et mesure de la rupture.** Le taux publié se recalcule à partir de ses deux entrées publiées (à environ 0,5 point près, les entrées étant arrondies à 0,1 M). La ligne « 2024 (projection) » rapporte les titulaires actifs de 2024 à la projection de 28,2 M que BAM cite : c'est le taux 2024 sur l'ancienne base.

# %%
p = P.load()
rb = P.rate_break(p)
rb.to_csv(TABLES / "holding_rate_break_2024.csv")
display(rb)
r23, r24, r24p = rb.loc["2023", "rate_recomputed_pct"], rb.loc["2024", "rate_recomputed_pct"], rb.loc["2024 (projection)", "rate_recomputed_pct"]
print(f"2023 -> 2024 (recalculé) : {r23:.1f} % -> {r24:.1f} % (+{r24 - r23:.1f} pt). Sur la base projection : {r24p:.1f} % (+{r24p - r23:.1f} pt). "
      f"Part due au dénominateur : {r24 - r24p:.1f} pt sur {r24 - r23:.1f}.")
gender = P.gender_series(p)
holders = P.holders_series(p)
gender.to_csv(TABLES / "holding_rate_gender.csv")
holders.to_csv(TABLES / "holders_first_time.csv")
display(gender)
display(holders)
print("Écart H/F (pts) :", ", ".join(f"{y} {v:.0f}" for y, v in gender["gap_pts"].items()))
print("Ratio F/H :", ", ".join(f"{y} {v:.2f}" for y, v in gender["female_to_male"].items()))
print(f"Pente de l'écart (MCO sur les années) : depuis 2018 {np.polyfit(gender.index, gender['gap_pts'], 1)[0]:+.2f} pt/an ; "
      f"depuis 2020 {np.polyfit(gender.loc[2020:].index, gender.loc[2020:, 'gap_pts'], 1)[0]:+.2f} pt/an")
print(f"Primo-bancarisés 2020 -> 2025 : {holders.loc[2020, 'first_time_holders_k']:.0f} k -> {holders.loc[2025, 'first_time_holders_k']:.0f} k ; part des femmes {holders.loc[2020, 'first_time_women_share_pct']:.0f} % -> {holders.loc[2025, 'first_time_women_share_pct']:.0f} %")

# %% [markdown]
# **Lecture de la rupture.** Entre 2023 et 2024, les titulaires d'un compte actif passent de 15,0 à 15,4 millions (+3 % selon BAM), et le dénominateur de 27,8 millions (projection 2023) à 26,8 millions (RGPH 2024). Sur l'ancienne base (projection 2024 de 28,2 M), le taux 2024 serait d'environ 54,6 % : l'essentiel de la hausse de 54 % à 58 % vient du changement de dénominateur, ce que BAM écrit elle-même (l'évolution « s'explique principalement » par le RGPH, fiche 2024 p. 2). 2025 est sur la même base que 2024 : la hausse de 58 % à 62 % est comparable (titulaires actifs +7 %, à 16,5 M).
#
# **Écart de genre.** Mesuré en points, l'écart vaut 23 points en 2018 comme en 2025 ; il monte à 27 en 2020 puis redescend. Sa tendance dépend donc de l'année de départ, et les taux étant publiés arrondis à l'entier, chaque écart est connu à environ 1 point près. Le changement de dénominateur de 2024 gonfle aussi l'écart en points (les deux taux sont multipliés par environ 28,2 / 26,8), mais pas le **ratio femmes/hommes**, qui ne dépend pas d'un dénominateur commun. Ce ratio progresse nettement (0,59 en 2018, 0,63 en 2023, 0,68 en 2025) : c'est la mesure retenue pour le rattrapage.

# %%
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.axvspan(2023.5, 2025.5, color="#f3f3f3")
ax.text(2023.6, 29, "Dénominateur RGPH 2024\n(rupture de série)", fontsize=8, color=INK2, va="bottom")
for col, label, color in [("male", "Hommes", MEN), ("female", "Femmes", WOMEN)]:
    ax.plot(gender.index, gender[col], color=color, marker="o", ms=4)
    ax.text(2025.15, gender.loc[2025, col], f"{label} {gender.loc[2025, col]:.0f} %", va="center", fontsize=9, color=INK2)
for y in [2018, 2020, 2023, 2025]:
    ax.annotate(f"{gender.loc[y, 'gap_pts']:.0f} pts", xy=(y, (gender.loc[y, 'male'] + gender.loc[y, 'female']) / 2),
                ha="center", fontsize=8, color=INK2, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))
ax.set_ylim(25, 80); ax.set_xlim(2017.6, 2026.6); ax.set_xticks(range(2018, 2026))
ax.set_ylabel("Taux de détention d'un compte (%, 15 ans et +)")
for y in [2018, 2025]:
    ax.text(y, gender.loc[y, "female"] - 4, f"F/H {gender.loc[y, 'female_to_male']:.2f}".replace(".", ","), ha="center", fontsize=8, color=INK2)
ax.set_title("L'écart reste d'environ 23 points depuis 2018,\nmais le ratio femmes/hommes progresse")
plots.source_note(ax, "Source : Bank Al-Maghrib, Statistiques sur les comptes bancaires 2020-2025 (2018 : graphique de la fiche 2020). Taux arrondis à l'entier.")
plots.save(fig, "fig5_detention_genre")
plt.show()

# %% [markdown]
# ### 2.1 Par âge (2023-2025)
# Les taux par âge ne sont lisibles que pour 2023-2025 (graphiques étiquetés). **Ne pas comparer 2023 et 2024** (rupture). On lit donc le profil 2025.

# %%
age = P.age_profile(p)
age.to_csv(TABLES / "holding_rate_age_sex.csv", index=False)
a25 = age[age["year"] == 2025].set_index("age_group")
display(a25)
print(f"Écart H/F maximal en 2025 : {a25['gap_pts'].max():.0f} pts ({a25['gap_pts'].idxmax()} ans) ; 15-20 ans : {a25.loc['15-20', 'gap_pts']:.0f} pt")

# %%
fig, ax = plt.subplots(figsize=(8, 4.2))
x = np.arange(len(a25))
ax.bar(x - 0.19, a25["male"], width=0.36, color=MEN, label="Hommes")
ax.bar(x + 0.19, a25["female"], width=0.36, color=WOMEN, label="Femmes")
for i, g in enumerate(a25["gap_pts"]):
    ax.text(i, max(a25["male"].iloc[i], a25["female"].iloc[i]) + 2, f"{g:.0f}", ha="center", fontsize=8, color=INK2)
ax.set_xticks(x, a25.index)
ax.set_xlabel("Tranche d'âge (ans) ; chiffre au-dessus = écart en points")
ax.set_ylabel("Taux de détention 2025 (%)")
ax.set_ylim(0, 100)
ax.legend(loc="upper left", ncols=2)
ax.set_title("L'écart de genre s'ouvre dès 20 ans et culmine\nà 30-40 ans (plus de 30 points)")
plots.source_note(ax, "Source : Bank Al-Maghrib, Statistiques sur les comptes bancaires 2025 (étiquettes des graphiques).")
plots.save(fig, "fig6_detention_age_genre")
plt.show()

# %% [markdown]
# ## 3. Volet déterminants (Global Findex 2025, Maroc)
#
# - 1 014 adultes interrogés en 2024 ; poids d'enquête `wgt`. **Rapprochement** : les taux pondérés recalculés ici (44,4 % ; femmes 34,7 % ; hommes 54,6 %) sont identiques aux valeurs publiées par la Banque mondiale (indicateurs FX.OWN.TOTL.ZS, .FE.ZS, .MA.ZS, année 2024 : 44,39 / 34,68 / 54,63, API WDI, mise à jour du 11/11/2026).
# - Le Findex (déclaratif, banque **ou** mobile money) donne un niveau plus bas que BAM (58 % en 2024, titulaires recensés par la Centrale des comptes). Les deux sources ne mesurent pas la même chose ; on n'utilise le Findex que pour les écarts **entre groupes**.
# - **Modèle** : logit, pondéré (poids normalisés en variance), erreurs-types robustes HC1. Le fichier public n'a ni strates ni grappes : les erreurs-types ignorent l'effet de plan et sont sans doute trop optimistes. Effets marginaux moyens (AME) en points de pourcentage, intervalles par bootstrap (500 tirages).
# - **Codage** vérifié sur les pages variables de la Microdata Library : `female` 1 = femme ; `urbanicity` 1 = rural ; `emp_in` 2 = hors population active ; `inc_q` 1 = 20 % les plus pauvres.

# %%
d = D.load()
desc = pd.concat({b: D.weighted_rate(d, b) for b in ["woman", "rural", "age_group", "education", "income_q", "out_of_workforce"]})
desc.to_csv(TABLES / "findex_weighted_rates.csv")
display(D.weighted_rate(d))
display(desc)
ws = d.groupby("woman").apply(lambda g: np.average(g["out_of_workforce"], weights=g["w"]), include_groups=False)
print(f"Part hors population active : femmes {ws[1]:.0%}, hommes {ws[0]:.0%}")

# %%
m1 = D.fit(d)
print(D.fit_summary(m1, d))
or1 = D.odds_ratios(m1)
or1.to_csv(TABLES / "logit_m1_odds_ratios.csv")
or1

# %%
ame1 = D.ame_bootstrap(d, reps=500)
ame1.to_csv(TABLES / "logit_m1_ame.csv")
ame1

# %% [markdown]
# **Robustesse.**
# - Modèle 2 : on ajoute l'usage d'Internet, le téléphone mobile et la détention d'une pièce d'identité. Ces variables sont en partie des conséquences ou des compagnons de la bancarisation (endogénéité) : elles servent à vérifier que l'effet du genre ne disparaît pas, pas à l'interpréter comme causal.
# - Modèle 1 non pondéré.
# - Écart de genre brut (pondéré) avec son intervalle bootstrap, à comparer à l'effet « toutes choses égales ».

# %%
m2 = D.fit(d, D.BASE_FORMULA + D.CHANNEL_TERMS)
print("Modèle 2 :", D.fit_summary(m2, d))
or2 = D.odds_ratios(m2)
or2.to_csv(TABLES / "logit_m2_odds_ratios.csv")
ame2 = D.ame(m2, d)
m1u = D.fit(d, weighted=False)
robust = pd.DataFrame({"M1 pondéré": ame1["ame_pts"], "M1 non pondéré": D.ame(m1u, d), "M2 (+ canaux)": ame2})
robust.to_csv(TABLES / "logit_robustness_ame.csv")
display(robust)

rng = np.random.default_rng(7)
def raw_gap(s):
    return (np.average(s.loc[s.woman == 0, "account"], weights=s.loc[s.woman == 0, "w"])
            - np.average(s.loc[s.woman == 1, "account"], weights=s.loc[s.woman == 1, "w"])) * 100
gaps = [raw_gap(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(1000)]
gap_raw = raw_gap(d)
print(f"Écart brut H/F (Findex) : {gap_raw:.1f} pts, IC 95 % [{np.percentile(gaps, 2.5):.1f} ; {np.percentile(gaps, 97.5):.1f}]")
print(f"Écart à caractéristiques égales (AME, M1) : {-ame1.loc['Femme (vs homme)', 'ame_pts']:.1f} pts, soit {-ame1.loc['Femme (vs homme)', 'ame_pts'] / gap_raw:.0%} de l'écart brut")

# %%
fig, ax = plt.subplots(figsize=(8, 5))
a = ame1.iloc[::-1]
y = np.arange(len(a))
sig = (a["ci_low"] > 0) | (a["ci_high"] < 0)
ax.hlines(y, a["ci_low"], a["ci_high"], color=np.where(sig, BLUE, GRAY), lw=2)
ax.scatter(a["ame_pts"], y, color=np.where(sig, BLUE, GRAY), s=36, zorder=3)
hl = list(a.index).index("Femme (vs homme)")
ax.scatter(a["ame_pts"].iloc[hl], hl, color=ORANGE, s=60, zorder=4)
ax.hlines(hl, a["ci_low"].iloc[hl], a["ci_high"].iloc[hl], color=ORANGE, lw=2.5)
ax.axvline(0, color=INK2, lw=0.8)
ax.set_yticks(y, a.index, fontsize=8.5)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Effet marginal moyen sur la probabilité d'avoir un compte (points de %), IC 95 % bootstrap")
ax.set_title("À âge, éducation, revenu et activité égaux, une femme a une probabilité\nd'avoir un compte inférieure de 15 points à celle d'un homme")
plots.source_note(ax, "Source : Banque mondiale, Global Findex 2025, Maroc (n = 1 010). Logit pondéré. Gris : intervalle contenant 0.")
plots.save(fig, "fig7_effets_marginaux")
plt.show()

# %% [markdown]
# ### 3.1 Les femmes hors de la population active : le groupe cible de la recommandation 2
# Deux questions distinctes. **Où sont les adultes sans compte ?** Taux de détention, part des adultes et part des adultes sans compte, par sexe et activité (pondérés, IC bootstrap). **L'écart de genre est-il plus fort hors de la population active, à caractéristiques égales ?** Logit avec une interaction femme × hors population active ; effet marginal du genre dans chaque groupe d'activité.

# %%
grp = D.group_profile(d)
grp.to_csv(TABLES / "findex_women_out_of_workforce.csv")
display(grp[["rate_pct", "rate_pct_ci_low", "rate_pct_ci_high", "share_adults_pct", "share_unbanked_pct",
             "share_unbanked_pct_ci_low", "share_unbanked_pct_ci_high", "n"]])
gba, gba_test = D.gender_by_activity(d)
gba.to_csv(TABLES / "logit_gender_by_activity.csv")
display(gba)
print(f"Interaction femme × hors population active : odds ratio {gba_test['interaction_odds_ratio']:.2f}, p = {gba_test['interaction_p_value']:.2f}")
fo = grp.loc["Femmes hors population active"]
print(f"Femmes hors population active : {fo['share_adults_pct']:.0f} % des adultes, taux {fo['rate_pct']:.0f} % "
      f"[{fo['rate_pct_ci_low']:.0f} ; {fo['rate_pct_ci_high']:.0f}], {fo['share_unbanked_pct']:.0f} % des adultes sans compte "
      f"[{fo['share_unbanked_pct_ci_low']:.0f} ; {fo['share_unbanked_pct_ci_high']:.0f}]")

# %% [markdown]
# **Lecture.** Les femmes hors de la population active sont le groupe le plus nombreux et le moins bancarisé : elles forment environ la moitié des adultes sans compte. C'est ce **volume** qui justifie de les cibler. En revanche, l'écart de genre à caractéristiques égales n'est pas significativement plus fort hors de la population active que parmi les actifs (interaction non significative) : être hors emploi ne crée pas un handicap propre aux femmes, il se cumule avec l'écart de genre.

# %% [markdown]
# ### 3.2 Raisons citées par les adultes sans compte en institution financière
# Question posée seulement aux non-titulaires ; plusieurs réponses possibles.

# %%
reasons = D.reasons_unbanked(d)
reasons.to_csv(TABLES / "findex_reasons_unbanked.csv")
reasons

# %% [markdown]
# ## 4. Test des hypothèses

# %%
gap_ci = (np.percentile(gaps, 2.5), np.percentile(gaps, 97.5))
f_ame = ame1.loc["Femme (vs homme)"]
verdicts = pd.DataFrame([
    {"hypothèse": "H1 : accès physique très inégal et qui ne suit pas la population",
     "verdict": "Partiellement validée",
     "preuve": (f"Inégal : de {reg['branches_per_10k'].min():.2f} à {reg['branches_per_10k'].max():.2f} guichets/10 000 hab. entre régions, "
                f"de {p_ok['branches_per_10k'].min():.2f} à {p_ok['branches_per_10k'].max():.2f} entre provinces (CV pondéré {conc_prov.loc['Guichets', 'cv_per_capita']:.2f}). "
                f"Mais en moyenne les guichets suivent la population : pente log-log {elas.loc['branches', 'slope']:.2f} "
                f"[IC {elas.loc['branches', 'ci_low']:.2f} ; {elas.loc['branches', 'ci_high']:.2f}], Gini provincial {conc_prov.loc['Guichets', 'gini_vs_population']:.2f}. "
                "L'inégalité suit l'urbanisation (corrélation 0,58), pas la taille.")},
    {"hypothèse": "H2 : dépôts et surtout crédits bien plus concentrés que les guichets",
     "verdict": "Validée",
     "preuve": (f"Gini provincial : guichets {conc_prov.loc['Guichets', 'gini_vs_population']:.2f}, dépôts {conc_prov.loc['Dépôts', 'gini_vs_population']:.2f}, "
                f"crédits {conc_prov.loc['Crédits', 'gini_vs_population']:.2f}. Casablanca-Settat : {casa['share_population']:.0%} de la population, "
                f"{casa['share_branches']:.0%} des guichets, {casa['share_deposits_mmad']:.0%} des dépôts, {casa['share_credits_mmad']:.0%} des crédits. "
                "Limite : les crédits sont comptés à la localité du guichet qui les accorde (sièges, grandes entreprises).")},
    {"hypothèse": "H3 : écart H/F en baisse mais > 20 points",
     "verdict": "Partiellement validée : > 20 points confirmé ; pas de baisse en points depuis 2018, rattrapage en ratio",
     "preuve": (f"BAM : {gender.loc[2018, 'gap_pts']:.0f} pts en 2018, {gender.loc[2020, 'gap_pts']:.0f} en 2020 (pic), {gender.loc[2025, 'gap_pts']:.0f} en 2025 ; "
                f"ratio femmes/hommes {gender.loc[2018, 'female_to_male']:.2f} -> {gender.loc[2025, 'female_to_male']:.2f}. "
                f"Findex 2024 : {gap_raw:.1f} pts [IC {gap_ci[0]:.1f} ; {gap_ci[1]:.1f}], soit autour de 20 points. "
                f"Les femmes font {holders.loc[2025, 'first_time_women_share_pct']:.0f} % des primo-bancarisés 2025 contre {holders.loc[2025, 'women_share_holders_pct']:.0f} % du stock.")},
    {"hypothèse": "H4 : le genre reste significatif à caractéristiques égales",
     "verdict": "Validée",
     "preuve": (f"AME femme = {f_ame['ame_pts']:.1f} pts [IC bootstrap {f_ame['ci_low']:.1f} ; {f_ame['ci_high']:.1f}], odds ratio {or1.loc['woman', 'odds_ratio']:.2f} (p < 0,001). "
                f"Environ {-f_ame['ame_pts'] / gap_raw:.0%} de l'écart brut subsiste ; stable sans pondération ({robust.loc['Femme (vs homme)', 'M1 non pondéré']:.1f}) "
                f"et avec Internet, téléphone et pièce d'identité ({robust.loc['Femme (vs homme)', 'M2 (+ canaux)']:.1f}). Association, pas causalité.")},
]).set_index("hypothèse")
verdicts.to_csv(TABLES / "hypotheses_verdicts.csv")
with pd.option_context("display.max_colwidth", None):
    display(verdicts)

# %% [markdown]
# ## 5. Limites
# - **Erreur écologique.** Les ratios territoriaux décrivent des provinces : une province bien dotée en guichets peut compter beaucoup d'exclus, et inversement. Au niveau individuel, le Findex ne détecte pas d'effet « rural » propre une fois l'éducation, l'âge, le revenu et l'activité contrôlés (AME -1 pt, IC de -9 à +6) : c'est une absence de preuve, pas une preuve d'absence, l'échantillon ne permettant pas d'exclure un effet de quelques points. Les deux lectures ne se contredisent pas, elles ne portent pas sur la même unité.
# - **Localisation comptable.** Comptes, dépôts et crédits sont rattachés au guichet, pas au domicile du client ni au lieu de l'investissement. La concentration des crédits à Casablanca reflète en partie la localisation des sièges et des grandes entreprises.
# - **Périmètre.** Banques conventionnelles seulement (les banques participatives ont 210 guichets en 2025, data.gov.ma) ; ni microcrédit, ni paiement mobile, ni réseau des agents de paiement.
# - **Dénominateurs.** Population totale (pas adulte) fixée au RGPH 2024 pour toutes les années ; rupture 2024 dans les taux BAM.
# - **Findex.** 1 014 répondants : intervalles larges (± 7 pts sur l'effet du genre), pas de plan de sondage dans le fichier public, quintiles de revenu non monotones (Q4 sous Q1, non significatif). Pas de ventilation régionale possible.
# - **Causalité.** Aucun résultat de ce notebook n'est causal : ni l'effet du genre (qui peut refléter des normes, l'accès à l'emploi formel ou la répartition des comptes dans le ménage), ni le lien entre guichets et comptes.
