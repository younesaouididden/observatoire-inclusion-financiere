"""Write the Power BI report pages (PBIR, enhanced report format) of the observatory dashboard.

    python -m dashboard.powerbi_report

The project shell (Observatoire.pbip, .platform, definition.pbir, version.json, base theme) comes from
Microsoft's `powerbi-report-author scaffold`; this script writes everything that carries content:
report.json (custom theme, map shapes), the five pages and their visuals. Titles are the action titles
of the synthesis note (resultats/phase4/note_de_synthese.md). Validate with
`powerbi-report-author validate dashboard/powerbi/Observatoire.pbip`.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from .geo import GEO_DIR

PBI_DIR = Path(__file__).resolve().parent / "powerbi"
REPORT = PBI_DIR / "Observatoire.Report"
DEF = REPORT / "definition"
RES = REPORT / "StaticResources" / "RegisteredResources"
THEME_FILE = PBI_DIR / "theme_observatoire.json"

VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
PAGES_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"

INK, INK2, GRAY = "#191919", "#666666", "#9c9c9c"
BLUE, ORANGE = "#257de0", "#f47230"
LIGHT_BLUE, DARK_BLUE, GREEN = "#84b9f3", "#0f4a96", "#00b894"
SOURCES = ("Sources : Bank Al-Maghrib ; HCP, RGPH 2024 ; Banque mondiale, Global Findex 2025 ; data.gov.ma (ODbL) ; "
           "contours © contributeurs OpenStreetMap. Calculs de l'auteur. Indicateurs publiés sous ODbL.")


def _id(*parts: str) -> str:
    """Stable 20-hex-character names, so regenerating the report gives clean diffs."""
    return hashlib.sha1("/".join(parts).encode()).hexdigest()[:20]


# --- Expression helpers ------------------------------------------------------------------------------

def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_: str) -> dict:
    return {"solid": {"color": lit(hex_)}}


def col(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(entity: str, prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


AGG = {"Sum": 0, "Avg": 1, "Min": 3, "Max": 4}


def agg(entity: str, prop: str, fn: str = "Sum") -> dict:
    return {"Aggregation": {"Expression": col(entity, prop), "Function": AGG[fn]}}


def proj(field: dict, display: str | None = None, active: bool = False) -> dict:
    if "Column" in field:
        e, p = field["Column"]["Expression"]["SourceRef"]["Entity"], field["Column"]["Property"]
        q, n = f"{e}.{p}", p
    elif "Measure" in field:
        e, p = field["Measure"]["Expression"]["SourceRef"]["Entity"], field["Measure"]["Property"]
        q, n = f"{e}.{p}", p
    else:
        c = field["Aggregation"]["Expression"]["Column"]
        e, p = c["Expression"]["SourceRef"]["Entity"], c["Property"]
        fn = {v: k for k, v in AGG.items()}[field["Aggregation"]["Function"]]
        label = {"Sum": "Sum of", "Avg": "Average of", "Min": "Min of", "Max": "Max of"}[fn]
        q, n = f"{fn}({e}.{p})", f"{label} {p}"
    out = {"field": field, "queryRef": q, "nativeQueryRef": n}
    if display:
        out["displayName"] = display
    if active:
        out["active"] = True
    return out


def value_selector(entity: str, prop: str, value: str) -> dict:
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col(entity, prop),
                                                 "Right": {"Literal": {"Value": "'" + value.replace("'", "''") + "'"}}}}}]}


# --- Visual builders ---------------------------------------------------------------------------------

class Page:
    def __init__(self, key: str, name: str):
        self.key, self.name, self.visuals = key, name, []
        self.page_id = _id("page", key)
        self.z = 0

    def add(self, vtype: str, pos: tuple, query: dict | None = None, objects: dict | None = None,
            title: str | None = None, sort: dict | None = None, vco: dict | None = None) -> None:
        x, y, w, h = pos
        self.z += 1000
        visual = {"visualType": vtype}
        if query is not None:
            visual["query"] = {"queryState": query}
            if sort:
                visual["query"]["sortDefinition"] = sort
        if objects:
            visual["objects"] = objects
        container = dict(vco or {})
        if vtype != "textbox":
            container.setdefault("subTitle", [{"properties": {"show": lit(False)}}])
        if title is not None:
            container["title"] = [{"properties": {"show": lit(True), "text": lit(title), "fontSize": lit(12),
                                                  "fontColor": color(INK), "bold": lit(True), "titleWrap": lit(True)}}]
        elif vtype not in ("textbox",):
            container.setdefault("title", [{"properties": {"show": lit(False)}}])
        if container:
            visual["visualContainerObjects"] = container
        self.visuals.append({
            "$schema": VC_SCHEMA,
            "name": _id(self.key, str(len(self.visuals))),
            "position": {"x": x, "y": y, "z": self.z, "width": w, "height": h, "tabOrder": self.z},
            "visual": visual,
        })

    def text(self, pos: tuple, runs: list[list[tuple]], align: str = "left") -> None:
        """runs: one list per paragraph of (text, size_pt, color, bold)."""
        paragraphs = []
        for para in runs:
            text_runs = []
            for text, size, fg, bold in para:
                style = {"fontFamily": "Segoe UI Semibold" if bold else "Segoe UI", "fontSize": f"{size}pt",
                         "color": fg}
                text_runs.append({"value": text, "textStyle": style})
            paragraphs.append({"textRuns": text_runs, "horizontalTextAlignment": align})
        no = {"show": lit(False)}
        self.add("textbox", pos, objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
                 vco={"background": [{"properties": no}], "border": [{"properties": no}]})

    def header(self, title: str, subtitle: str, footer: str) -> None:
        # The footer box holds two lines at 8 pt (footer, then sources): a longer footer wraps and the
        # box shows a scrollbar in Power BI.
        if len(footer) > 250:
            raise ValueError(f"Footer of page {self.name!r} too long for one line ({len(footer)} > 250 characters)")
        self.text((20, 8, 1240, 46), [[(title, 18, INK, True)]])
        self.text((20, 50, 1240, 36), [[(subtitle, 10, INK2, False)]])
        self.text((20, 672, 1240, 46), [[(footer, 8, INK2, False)], [(SOURCES, 8, GRAY, False)]])

    def card(self, pos: tuple, measure: str, label: str) -> None:
        self.add("card", pos, {"Values": {"projections": [proj(meas("_Mesures", measure), display=label)]}},
                 objects={"labels": [{"properties": {"fontSize": lit(26), "color": color(INK)}}],
                          "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(10),
                                                             "color": color(INK2)}}]},
                 vco={"border": [{"properties": {"show": lit(True), "color": color("#e6e6e6"),
                                                 "radius": lit(6)}}]})


def y_sort(field: dict, direction: str = "Descending") -> dict:
    return {"sort": [{"field": field, "direction": direction}], "isDefaultSort": True}


def table(page: Page, pos: tuple, fields: list[tuple], title: str | None, total: bool = False,
          sort: dict | None = None) -> None:
    """fields: (field, header) or (field, header, width in px)."""
    projs = [proj(f[0], display=f[1]) for f in fields]
    widths = [{"properties": {"value": lit(f[2])}, "selector": {"metadata": pr["queryRef"]}}
              for f, pr in zip(fields, projs) if len(f) > 2]
    objects = {"values": [{"properties": {"fontSize": lit(9), "wordWrap": lit(True)}}],
               "columnHeaders": [{"properties": {"fontSize": lit(9), "bold": lit(True), "wordWrap": lit(True)}}],
               "total": [{"properties": {"totals": lit(total)}}]}
    if widths:
        objects["columnWidth"] = widths
    page.add("tableEx", pos, {"Values": {"projections": projs}}, title=title, objects=objects, sort=sort)


# --- Pages -------------------------------------------------------------------------------------------

def page_national() -> Page:
    p = Page("national", "1. Vue nationale")
    p.header("La bancarisation progresse, mais le réseau d'agences recule",
             "Données : taux de détention déc. 2025 (BAM) ; guichets, dépôts, crédits déc. 2025 (BAM, banques conventionnelles).",
             "Ruptures : 2015 non publié ; 2021 : -516 guichets (fermetures réelles) ; 2024 : titulaires rapportés au RGPH "
             "2024 et non plus à la projection, d'où environ 3 des 4 points de hausse (point gris : ancienne base). Dirhams courants.")
    for i, (m, label) in enumerate([("KPI taux de détention", "Adultes titulaires d'un compte actif (2025)"),
                                    ("KPI écart de genre (points)", "Écart hommes-femmes, en points (2025)"),
                                    ("KPI guichets fermés depuis 2019", "Guichets conventionnels, 2019-2025"),
                                    ("KPI provinces rurales sous-desservies", "Provinces rurales sous-desservies")]):
        p.card((20 + i * 310, 90, 300, 100), m, label)
    # One line per denominator, not joined across the 2024 break, plus 2024 on the old basis (grey point).
    bases = [("Base projections HCP (jusqu'en 2023)", BLUE),
             ("Base RGPH 2024 (depuis 2024)", DARK_BLUE),
             ("2024 sur l'ancienne base", GRAY)]
    p.add("lineChart", (20, 205, 610, 460), {
        "Category": {"projections": [proj(col("fact_holding_rate_basis", "year"), "Année", active=True)]},
        "Series": {"projections": [proj(col("fact_holding_rate_basis", "basis"), "Base")]},
        "Y": {"projections": [proj(agg("fact_holding_rate_basis", "holding_rate_pct"), "Taux de détention (%)")]},
    }, title="Le taux de détention passe de 47 % à 62 % entre 2018 et 2025, dont environ 3 points dus au "
             "changement de dénominateur en 2024",
        # No label on the grey point: next to the 2024 point of the new basis, Power BI moved the two labels
        # apart and each ended up beside the other point. Its value (55 %) is in the tooltip and the note.
        objects={"labels": [{"properties": {"show": lit(True), "fontSize": lit(9)}},
                            {"properties": {"show": lit(False)},
                             "selector": value_selector("fact_holding_rate_basis", "basis", bases[2][0])}],
                 "legend": [{"properties": {"show": lit(True), "position": lit("Top"), "fontSize": lit(8)}}],
                 "lineStyles": [{"properties": {"showMarker": lit(True), "markerSize": lit(5)}}],
                 "dataPoint": [{"properties": {"fill": color(c)},
                                "selector": value_selector("fact_holding_rate_basis", "basis", b)} for b, c in bases],
                 "valueAxis": [{"properties": {"start": lit(0), "end": lit(100)}}]})
    y = [proj(agg("fact_national_year", "branches_index_2016"), "Guichets"),
         proj(agg("fact_national_year", "deposits_index_2016"), "Dépôts"),
         proj(agg("fact_national_year", "credits_index_2016"), "Crédits")]
    p.add("lineChart", (650, 205, 610, 460), {
        "Category": {"projections": [proj(col("fact_national_year", "year"), "Année", active=True)]},
        "Y": {"projections": y},
    }, title="Depuis 2019, les guichets reculent de 17 % alors que les dépôts augmentent de 44 % et les crédits de "
             "33 % en dirhams courants (indice base 100 en 2016)",
        objects={"lineStyles": [{"properties": {"showMarker": lit(True), "markerSize": lit(5)}}],
                 "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}],
                 "dataPoint": [{"properties": {"fill": color(c)}, "selector": {"metadata": pr["queryRef"]}}
                               for pr, c in zip(y, [ORANGE, BLUE, GREEN])]})
    return p


def page_gender() -> Page:
    p = Page("gender", "2. Genre et âge")
    p.header("L'écart entre hommes et femmes ne se réduit pas encore en points",
             "Données : taux de détention BAM déc. 2025 (comptes actifs, adultes résidents) ; Global Findex 2025 "
             "(enquête 2024, 1 014 adultes).",
             "* Rupture 2024 : dénominateur RGPH 2024 ; les taux par âge de 2023 et 2024 ne sont pas comparables, seul 2025 "
             "est montré. Findex : régression logistique pondérée ; intervalles de confiance à 95 % (bootstrap) dans les "
             "info-bulles.")
    p.add("lineChart", (20, 90, 620, 185), {
        "Category": {"projections": [proj(col("fact_profile_sex_long", "year_axis"), "Année", active=True)]},
        "Series": {"projections": [proj(col("fact_profile_sex_long", "sex"), "Sexe")]},
        "Y": {"projections": [proj(agg("fact_profile_sex_long", "holding_rate_pct"), "Taux de détention (%)")]},
    }, title="23 points d'écart en 2025 comme en 2018 ; ratio femmes/hommes de 0,59 à 0,68",
        objects={"lineStyles": [{"properties": {"showMarker": lit(True), "markerSize": lit(5)}}],
                 "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}],
                 "valueAxis": [{"properties": {"start": lit(0), "end": lit(100)}}],
                 "dataPoint": [{"properties": {"fill": color(c)},
                                "selector": value_selector("fact_profile_sex_long", "sex", s)}
                               for s, c in [("Hommes", BLUE), ("Femmes", ORANGE)]]})
    ame_y = agg("fact_findex_ame", "ame_pts")
    p.add("barChart", (20, 285, 620, 385), {
        "Category": {"projections": [proj(col("fact_findex_ame", "characteristic"), "Caractéristique", active=True)]},
        "Series": {"projections": [proj(col("fact_findex_ame", "significance"), "Effet")]},
        "Y": {"projections": [proj(ame_y, "Effet sur la probabilité d'avoir un compte (points)")]},
        "Tooltips": {"projections": [proj(agg("fact_findex_ame", "ci_low", "Min"), "IC 95 % : borne basse"),
                                     proj(agg("fact_findex_ame", "ci_high", "Max"), "IC 95 % : borne haute")]},
    }, title="À caractéristiques égales, être une femme (-15 points) ou avoir 15-24 ans (-17) reste associé "
             "à une moindre détention",
        objects={"legend": [{"properties": {"show": lit(True), "position": lit("Top")}}],
                 "labels": [{"properties": {"show": lit(True), "fontSize": lit(7)}}],
                 "categoryAxis": [{"properties": {"fontSize": lit(7), "preferredCategoryWidth": lit(10), "innerPadding": lit(20)}}],
                 "valueAxis": [{"properties": {"show": lit(False)}}],
                 "dataPoint": [{"properties": {"fill": color(c)},
                                "selector": value_selector("fact_findex_ame", "significance", s)}
                               for s, c in [("Significatif", BLUE),
                                            ("Non significatif (IC à 95 % contient 0)", "#c8c8c8")]]})
    p.card((660, 90, 295, 100), "KPI ratio femmes/hommes", "Taux des femmes / taux des hommes (2025)")
    p.card((965, 90, 295, 100), "KPI femmes parmi les primo-bancarisés",
           "Femmes parmi les primo-bancarisés (2025)")
    p.add("clusteredColumnChart", (660, 200, 600, 215), {
        "Category": {"projections": [proj(col("fact_profile_age_long", "age_group"), "Âge", active=True)]},
        "Series": {"projections": [proj(col("fact_profile_age_long", "sex"), "Sexe")]},
        "Y": {"projections": [proj(agg("fact_profile_age_long", "holding_rate_pct"), "Taux de détention (%)")]},
    }, title="En 2025, l'écart s'ouvre dès 20 ans et culmine à 33 points entre 35 et 40 ans",
        objects={"legend": [{"properties": {"show": lit(True), "position": lit("Top")}}],
                 "labels": [{"properties": {"show": lit(True), "fontSize": lit(8)}}],
                 "dataPoint": [{"properties": {"fill": color(c)},
                                "selector": value_selector("fact_profile_age_long", "sex", s)}
                               for s, c in [("Hommes", BLUE), ("Femmes", ORANGE)]]})
    gl = "fact_findex_groups_long"
    p.add("clusteredColumnChart", (660, 425, 600, 245), {
        "Category": {"projections": [proj(col(gl, "group"), "Groupe", active=True)]},
        "Series": {"projections": [proj(col(gl, "measure"), "Mesure")]},
        "Y": {"projections": [proj(agg(gl, "pct"), "%")]},
        "Tooltips": {"projections": [proj(agg(gl, "ci_low", "Min"), "IC 95 % : borne basse"),
                                     proj(agg(gl, "ci_high", "Max"), "IC 95 % : borne haute"),
                                     proj(agg(gl, "n", "Max"), "Personnes interrogées")]},
    }, title="Femmes hors de la population active : 40 % des adultes, 30 % ont un compte, la moitié des adultes "
             "sans compte (Findex 2024)",
        sort=y_sort(col(gl, "group"), "Ascending"),
        objects={"legend": [{"properties": {"show": lit(True), "position": lit("Top"), "fontSize": lit(8)}}],
                 "labels": [{"properties": {"show": lit(True), "fontSize": lit(8)}}],
                 "categoryAxis": [{"properties": {"fontSize": lit(8)}}],
                 "valueAxis": [{"properties": {"show": lit(False)}}],
                 "dataPoint": [{"properties": {"fill": color(c)}, "selector": value_selector(gl, "measure", m)}
                               for m, c in [("Part des adultes", GRAY), ("Taux de détention d'un compte", BLUE),
                                            ("Part des adultes sans compte", ORANGE)]]})
    return p


# The shape map ignores per-value colours and colours the legend entries in the order of the theme's
# dataColors. The legend is sorted from the least to the best equipped group, so the theme
# (theme_observatoire.json) starts with this gradient: orange for the rural group, as everywhere in the
# note, then blues from light to dark. Every other chart sets its colours explicitly.
TYPOLOGY_COLORS = [("Provinces rurales sous-desservies", ORANGE), ("Provinces intermédiaires", LIGHT_BLUE),
                   ("Pôles urbains bien desservis", "#2370cd"), ("Métropoles financières", DARK_BLUE)]


def page_map() -> Page:
    p = Page("map", "3. Carte des provinces")
    p.header("Un cinquième de la population vit dans des provinces rurales nettement sous-desservies",
             "Données : typologie déc. 2024 (guichets, comptes et encours des résidents, crédits, part urbaine ; BAM, "
             "HCP) ; guichets par région déc. 2025.",
             "Typologie : k-means sur 73 provinces (2024), puis Aousserd et Moulay Yacoub rattachées. Comptes : résidents. "
             "Médiouna et Moulay Yacoub sont périurbaines (guichets de Casablanca et Fès) ; sans elles : 20 provinces, 7,2 M d'hab.")
    p.add("shapeMap", (20, 90, 620, 580), {
        "Category": {"projections": [proj(col("dim_province", "province_code"), "Province", active=True)]},
        "Series": {"projections": [proj(col("dim_province", "typology_label"), "Groupe")]},
        "Tooltips": {"projections": [proj(agg("dim_province", "province_name", "Min"), "Nom")]},
    }, sort=y_sort(col("dim_province", "typology_label"), "Descending"), title="22 provinces rurales sous-desservies réunissent 7,7 millions d'habitants (21 % de la population)",
        objects={
            "shape": [{"properties": {
                "map": {"geoJson": {"type": lit("packaged"), "name": lit("provinces"),
                                    "content": {"expr": {"ResourcePackageItem": {
                                        "PackageName": "RegisteredResources", "PackageType": 1,
                                        "ItemName": "provinces.json"}}}}},
                "projectionEnum": lit("mercator")}}],
            "legend": [{"properties": {"show": lit(True), "fontSize": lit(8), "position": lit("TopCenter")}}],
            # Colours: see TYPOLOGY_COLORS (theme order, rural group first in orange).
            "dataPoint": [{"properties": {"showAllDataPoints": lit(True)}}]})
    table(p, (660, 90, 600, 230), [
        (col("fact_typology_profile", "typology_label"), "Groupe", 200),
        (agg("fact_typology_profile", "n_provinces"), "Prov.", 50),
        (agg("fact_typology_profile", "population_share"), "Population", 80),
        (agg("fact_typology_profile", "branches_per_10k"), "Guichets / 10 000 hab.", 110),
        (agg("fact_typology_profile", "accounts_resident_per_1000"), "Comptes / 1 000 hab.", 110),
    ], "Rurales : 0,62 guichet / 10 000 hab. et 284 comptes / 1 000 hab., contre 1,49 et 715 au national (2024)",
        sort=y_sort(col("fact_typology_profile", "typology_label")))
    m = meas("_Mesures", "Guichets pour 10 000 hab.")
    p.add("barChart", (660, 330, 600, 340), {
        "Category": {"projections": [proj(col("dim_region", "region_name"), "Région", active=True)]},
        "Y": {"projections": [proj(m, "Guichets pour 10 000 hab. (déc. 2025)")]},
    }, title="Guichets pour 10 000 hab. : de 0,87 (Drâa-Tafilalet) à 2,08 (Oriental)",
        sort=y_sort(m), objects={"labels": [{"properties": {"show": lit(True), "fontSize": lit(8)}}],
                                 "categoryAxis": [{"properties": {"fontSize": lit(8), "preferredCategoryWidth": lit(10), "innerPadding": lit(20)}}],
                 "valueAxis": [{"properties": {"show": lit(False)}}],
                                 "dataPoint": [{"properties": {"fill": color(BLUE)}}]})
    return p


def page_access() -> Page:
    p = Page("access", "4. Accès physique")
    p.header("Plus on passe du guichet au crédit, plus l'activité se concentre",
             "Données : guichets, dépôts, crédits déc. 2025 ; comptes et encours des résidents déc. 2024 (BAM) ; "
             "population RGPH 2024 (HCP).",
             "Crédits comptés au guichet qui les accorde (lieu d'enregistrement, pas accès des ménages). Banques "
             "conventionnelles, dirhams courants. Tableau : 2025 par défaut (guichets, crédits), 2024 (comptes) ; ruptures des comptes en 2017 et 2022.")
    p.add("lineChart", (20, 90, 500, 360), {
        "Category": {"projections": [proj(col("fact_lorenz_provinces", "cum_population_share"),
                                          "Part cumulée de la population", active=True)]},
        "Series": {"projections": [proj(col("fact_lorenz_provinces", "resource"), "Ressource")]},
        "Y": {"projections": [proj(agg("fact_lorenz_provinces", "cum_resource_share"), "Part cumulée de la ressource")]},
    }, title="Les guichets suivent à peu près la population (Gini 0,32), les dépôts moins (0,53), les crédits "
             "beaucoup moins (0,76)",
        objects={"legend": [{"properties": {"show": lit(True), "position": lit("Top"), "fontSize": lit(8)}}],
                 "dataPoint": [{"properties": {"fill": color(c)},
                                "selector": value_selector("fact_lorenz_provinces", "resource", r)}
                               for r, c in [("Guichets", BLUE), ("Comptes des résidents (2024)", LIGHT_BLUE),
                                            ("Dépôts", GREEN), ("Crédits", ORANGE),
                                            ("Répartition identique à la population", GRAY)]]})
    p.add("clusteredBarChart", (540, 90, 340, 360), {
        "Category": {"projections": [proj(col("fact_concentration", "resource"), "Ressource", active=True)]},
        "Y": {"projections": [proj(agg("fact_concentration", "casablanca_settat_share", "Avg"),
                                   "Part de Casablanca-Settat")]},
    }, title="Casablanca-Settat : 21 % de la population, 28 % des guichets, 66 % des crédits",
        objects={"labels": [{"properties": {"show": lit(True), "fontSize": lit(8)}}],
                 "dataPoint": [{"properties": {"fill": color(BLUE)}}]})
    ch = agg("fact_region_branch_change", "branches_change_pct")
    p.add("barChart", (900, 90, 360, 360), {
        "Category": {"projections": [proj(col("dim_region", "region_name"), "Région", active=True)]},
        "Y": {"projections": [proj(ch, "Variation des guichets 2019-2025 (%)")]},
    }, title="Guichets 2019-2025 : de -21 % (Casablanca-Settat) à +11 % (Dakhla)",
        sort=y_sort(ch, "Ascending"),
        objects={"labels": [{"properties": {"show": lit(True), "fontSize": lit(7)}}],
                 "categoryAxis": [{"properties": {"fontSize": lit(7), "preferredCategoryWidth": lit(10), "innerPadding": lit(20)}}],
                 "valueAxis": [{"properties": {"show": lit(False)}}],
                 "dataPoint": [{"properties": {"fill": color(GRAY)}}]})
    p.add("slicer", (20, 460, 170, 80), {
        "Values": {"projections": [proj(col("dim_year", "year"), "Année", active=True)]},
    }, objects={"data": [{"properties": {"mode": lit("Dropdown")}}]})
    table(p, (200, 460, 1060, 205), [
        (col("dim_region", "region_name"), "Région", 220),
        (meas("_Mesures", "Guichets pour 10 000 hab."), "Guichets / 10 000 hab. (2025 par défaut)", 140),
        (meas("_Mesures", "Comptes de résidents pour 1 000 hab."), "Comptes résidents / 1 000 hab. (2024 par défaut)", 160),
        (meas("_Mesures", "Encours des résidents par habitant (MAD)"), "Encours résidents / hab., MAD (2024 par défaut)", 160),
        (meas("_Mesures", "Crédits par habitant (MAD)"), "Crédits enregistrés / hab., MAD (2025 par défaut)", 160),
        (meas("_Mesures", "Part non résidente des comptes"), "Part non résidente des comptes (2024 par défaut)", 160),
    ], None, total=True)
    return p


def page_method() -> Page:
    p = Page("method", "5. Méthodologie et sources")
    p.header("Méthodologie, sources et ruptures de série",
             "Chaque chiffre du tableau de bord est recalculé par le code du projet (python run_pipeline.py, "
             "python notebooks/build_notebook.py, puis python -m dashboard.export).",
             "Détail : note de synthèse (resultats/phase4), journal des décisions (docs/decisions.md), méthode d'extraction "
             "et contrôles (docs/extraction.md, docs/qualite_donnees.md).")
    table(p, (20, 90, 1240, 230), [
        (col("meta_sources", "producer"), "Producteur", 150), (col("meta_sources", "dataset"), "Jeu de données", 400),
        (col("meta_sources", "period"), "Période", 250), (col("meta_sources", "licence"), "Licence et usage", 400),
    ], "Sources et licences")
    table(p, (20, 330, 760, 335), [
        (col("meta_breaks", "year_label"), "Année", 60), (col("meta_breaks", "series"), "Série", 120),
        (col("meta_breaks", "kind"), "Nature", 80), (col("meta_breaks", "description"), "Constat", 230),
        (col("meta_breaks", "treatment"), "Traitement", 230),
    ], "Ruptures, absences et choix de méthode à garder en tête")
    table(p, (800, 330, 460, 180), [(col("meta_data_dates", "label"), "Dernière donnée disponible", 420)],
          "Date des données")
    p.text((800, 515, 460, 155), [
        [("Limites", 10, INK, True)],
        [("Erreur écologique : les constats territoriaux portent sur des provinces, pas sur des personnes.", 8, INK2, False)],
        [("Localisation comptable : comptes, dépôts et crédits sont rattachés au guichet, pas au domicile.", 8, INK2, False)],
        [("Périmètre : banques conventionnelles, sans microfinance, paiement mobile ni agents.", 8, INK2, False)],
        [("Deux mesures de la détention : BAM (58 % en 2024, comptes actifs) et Findex (44 %, déclaratif).", 8, INK2, False)],
        [("Associations, pas de causalité.", 8, INK2, False)],
        [("Données retraitées : Bank Al-Maghrib n'est pas responsable de ces calculs. Code MIT, indicateurs ODbL "
          "(LICENCE_DONNEES.md).", 8, INK2, False)],
    ])
    return p


PAGES = [page_national, page_gender, page_map, page_access, page_method]


# --- Report-level files ------------------------------------------------------------------------------

def _report_json() -> None:
    path = DEF / "report.json"
    rep = json.loads(path.read_text(encoding="utf-8"))
    base = rep["themeCollection"]["baseTheme"]
    # The service applies a custom theme only when its item name, path and file name all match and end
    # with .json, and the theme's own "name" is that same file name.
    theme_name = json.loads(THEME_FILE.read_text(encoding="utf-8"))["name"] + ".json"
    rep["themeCollection"]["customTheme"] = {"name": theme_name,
                                             "reportVersionAtImport": base["reportVersionAtImport"],
                                             "type": "RegisteredResources"}
    rep["resourcePackages"] = [r for r in rep["resourcePackages"] if r["name"] != "RegisteredResources"]
    rep["resourcePackages"].append({"name": "RegisteredResources", "type": "RegisteredResources", "items": [
        {"name": theme_name, "path": theme_name, "type": "CustomTheme"},
        {"name": "provinces.json", "path": "provinces.json", "type": "ShapeMap"},
    ]})
    path.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    RES.mkdir(parents=True, exist_ok=True)
    for old in RES.glob("*.json"):
        old.unlink()
    theme = json.loads(THEME_FILE.read_text(encoding="utf-8"))
    theme["name"] = theme_name
    (RES / theme_name).write_text(json.dumps(theme, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.copyfile(GEO_DIR / "provinces.topojson", RES / "provinces.json")


def _shell() -> None:
    """Project files that Power BI Desktop rewrites without their $schema on save: restore them."""
    pbip = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0", "artifacts": [{"report": {"path": "Observatoire.Report"}}],
            "settings": {"enableAutoRecovery": True}}
    pbir = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0", "datasetReference": {"byPath": {"path": "../Observatoire.SemanticModel"}}}
    (PBI_DIR / "Observatoire.pbip").write_text(json.dumps(pbip, indent=2) + "\n", encoding="utf-8")
    (REPORT / "definition.pbir").write_text(json.dumps(pbir, indent=2) + "\n", encoding="utf-8")


def build() -> None:
    _shell()
    _report_json()
    pages_dir = DEF / "pages"
    if pages_dir.exists():
        shutil.rmtree(pages_dir)
    pages_dir.mkdir(parents=True)
    order = []
    for make in PAGES:
        p = make()
        order.append(p.page_id)
        d = pages_dir / p.page_id
        (d / "visuals").mkdir(parents=True)
        (d / "page.json").write_text(json.dumps({
            "$schema": PAGE_SCHEMA, "name": p.page_id, "displayName": p.name, "displayOption": "FitToPage",
            "height": 720, "width": 1280}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        for v in p.visuals:
            vd = d / "visuals" / v["name"]
            vd.mkdir()
            (vd / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (pages_dir / "pages.json").write_text(json.dumps({"$schema": PAGES_SCHEMA, "pageOrder": order,
                                                       "activePageName": order[0]}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    print(f"Report written to {REPORT}")
