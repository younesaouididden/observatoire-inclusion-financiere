"""Write the Power BI semantic model (TMDL, PBIP format) from the exported dashboard tables.

    python -m dashboard.powerbi_model [--data-folder <absolute path to dashboard/data>]

Generated from the Parquet schemas, so the model always matches what `dashboard.export` writes. Every
table is imported with Power Query `Parquet.Document` from the folder held in the `DataFolder`
parameter (absolute path: Power Query has no relative paths; change it in Power BI Desktop under
Transform data > Manage parameters after cloning the repository elsewhere).
"""

from __future__ import annotations

import argparse
import uuid
from pathlib import Path

import pandas as pd

from .export import OUT as DATA_DIR

PBI_DIR = Path(__file__).resolve().parent / "powerbi"
NAME = "Observatoire"
MODEL_DIR = PBI_DIR / f"{NAME}.SemanticModel"

# Columns summed by default; every other numeric column is "don't summarize" (ratios, shares, codes).
VOLUMES = {"branches", "accounts_resident", "accounts_core_all_depositors", "population", "deposits_mmad",
           "credits_mmad", "resident_deposits_mmad", "population_urban", "population_rural",
           "branches_2019", "branches_2025", "branches_change", "n"}
FORMATS = {
    "branches_per_10k": "0.00", "accounts_resident_per_1000": "#,0", "resident_deposits_mad_per_inh": "#,0",
    "deposits_mad_per_inh": "#,0", "credits_mad_per_inh": "#,0", "credit_to_deposit": "0.00",
    "urban_share": "0.0 %", "population": "#,0", "branches": "#,0", "accounts_resident": "#,0",
    "deposits_mmad": "#,0", "credits_mmad": "#,0", "resident_deposits_mmad": "#,0",
    "branches_change_pct": "0.0", "female_to_male": "0.00", "population_share": "0 %",
    "casablanca_settat_share": "0 %", "cum_population_share": "0 %", "cum_resource_share": "0 %", "ame_pts": "0",
    "holding_rate_pct": "0", "rate_all": "0", "pct": "0", "ci_low": "0", "ci_high": "0",
}

# Text columns displayed in a meaningful order rather than alphabetically.
SORT_BY = {("dim_region", "region_name"): "region_sort", ("fact_profile_age_long", "age_group"): "age_order",
           ("fact_profile_age", "age_group"): "age_order", ("fact_findex_ame", "characteristic"): "order",
           ("fact_concentration", "resource"): "resource_order", ("fact_profile_sex_long", "sex"): "sex_order",
           ("fact_profile_sex_long", "year_axis"): "year", ("fact_findex_groups", "group"): "group_order",
           ("fact_findex_groups_long", "group"): "group_order", ("fact_findex_groups_long", "measure"): "measure_order",
           ("fact_holding_rate_basis", "basis"): "basis_order"}

# Relationships:(many side table.column, one side table.column)
RELATIONSHIPS = [
    ("fact_region_year.region_code", "dim_region.region_code"),
    ("fact_region_year.year", "dim_year.year"),
    ("fact_province_year.province_code", "dim_province.province_code"),
    ("fact_province_year.year", "dim_year.year"),
    ("dim_province.region_code", "dim_region.region_code"),
    ("fact_region_branch_change.region_code", "dim_region.region_code"),
    ("fact_province_branch_change.province_code", "dim_province.province_code"),
    ("fact_national_year.year", "dim_year.year"),
    ("fact_profile_year.year", "dim_year.year"),
    ("fact_profile_sex_long.year", "dim_year.year"),
    ("fact_typology_profile.typology_group", "dim_province.typology_group"),
]
# fact_typology_profile -> dim_province is many-to-one the wrong way (one group, many provinces): it is
# declared from the profile side as a one-to-many filter by group instead.
ONE_SIDE_IS_MANY = {("fact_typology_profile.typology_group", "dim_province.typology_group")}

R = "fact_region_year"
BRANCH_YEAR, ACCOUNT_YEAR = 2025, 2024  # last December of each BAM table


def _in_year(expr: str, default: int) -> str:
    """Evaluate `expr` for the selected year, or for the last year of the series when none is selected."""
    return (f"VAR yr = IF(HASONEVALUE(dim_year[year]), VALUES(dim_year[year]), {default}) "
            f"RETURN CALCULATE({expr}, dim_year[year] = yr)")


def _per_inh(col: str, scale: str, default: int) -> str:
    return _in_year(f"DIVIDE(SUM({R}[{col}]), CALCULATE(SUM({R}[population]), NOT ISBLANK({R}[{col}]))) * {scale}",
                    default)


def _share(col: str, default: int) -> str:
    return _in_year(f"DIVIDE(SUM({R}[{col}]), CALCULATE(SUM({R}[{col}]), ALL(dim_region)))", default)


def _kpi(key: str) -> str:
    return f'CALCULATE(MAX(kpi_headlines[value]), kpi_headlines[key] = "{key}")'


MEASURES = [
    # name, DAX, format, folder, description
    ("Guichets", _in_year(f"SUM({R}[branches])", BRANCH_YEAR), "#,0", "Territoire",
     "Guichets des banques conventionnelles, décembre de l'année sélectionnée (2025 par défaut ; BAM)."),
    ("Guichets pour 10 000 hab.", _per_inh("branches", "10000", BRANCH_YEAR), "0.00", "Territoire",
     "Population légale RGPH 2024, toutes années (décision D2). Année sélectionnée, 2025 par défaut."),
    ("Comptes de résidents pour 1 000 hab.", _per_inh("accounts_resident", "1000", ACCOUNT_YEAR), "#,0", "Territoire",
     "Comptes chèques, courants, épargne et à terme des résidents (décisions D1 et D4). 2024 par défaut."),
    ("Encours des résidents par habitant (MAD)", _per_inh("resident_deposits_mmad", "1000000", ACCOUNT_YEAR), "#,0",
     "Territoire", "Encours des comptes des résidents, décembre (BAM). 2024 par défaut."),
    ("Crédits par habitant (MAD)", _per_inh("credits_mmad", "1000000", BRANCH_YEAR), "#,0", "Territoire",
     "Crédits comptabilisés au guichet qui les accorde : localisation de l'activité, pas accès des ménages."),
    ("Part non résidente des comptes", _in_year(
        f"DIVIDE(SUM({R}[accounts_core_all_depositors]) - SUM({R}[accounts_resident]), SUM({R}[accounts_core_all_depositors]))",
        ACCOUNT_YEAR), "0 %", "Territoire", "MRE et autres non-résidents, comptes chèques, courants, épargne et à terme."),
    ("Part de la population", _share("population", BRANCH_YEAR), "0 %", "Territoire", ""),
    ("Part des guichets", _share("branches", BRANCH_YEAR), "0 %", "Territoire", ""),
    ("Part des dépôts", _share("deposits_mmad", BRANCH_YEAR), "0 %", "Territoire", ""),
    ("Part des crédits", _share("credits_mmad", BRANCH_YEAR), "0 %", "Territoire", ""),
    ("KPI taux de détention", _kpi("holding_rate") + " / 100", "0 %", "Indicateurs clés",
     "Adultes résidents titulaires d'un compte actif, 2025 (BAM)."),
    ("KPI écart de genre (points)", _kpi("gender_gap"), "0", "Indicateurs clés", "Hommes moins femmes, 2025 (BAM)."),
    ("KPI ratio femmes/hommes", _kpi("female_to_male"), "0.00", "Indicateurs clés", ""),
    ("KPI femmes parmi les primo-bancarisés", _kpi("first_time_women") + " / 100", "0 %", "Indicateurs clés", ""),
    ("KPI guichets", _kpi("branches"), "#,0", "Indicateurs clés", "Décembre 2025, banques conventionnelles."),
    ("KPI guichets fermés depuis 2019", _kpi("branches_change"), "+#,0;-#,0;0", "Indicateurs clés", ""),
    ("KPI provinces rurales sous-desservies", _kpi("rural_provinces"), "0", "Indicateurs clés", ""),
    ("KPI part de la population des provinces rurales", _kpi("rural_population_share") + " / 100", "0 %",
     "Indicateurs clés", ""),
    ("Date des données : guichets", 'LOOKUPVALUE(meta_data_dates[label], meta_data_dates[key], "branches")', None,
     "Métadonnées", ""),
    ("Date des données : comptes", 'LOOKUPVALUE(meta_data_dates[label], meta_data_dates[key], "accounts")', None,
     "Métadonnées", ""),
    ("Date des données : profil", 'LOOKUPVALUE(meta_data_dates[label], meta_data_dates[key], "profile")', None,
     "Métadonnées", ""),
    ("Date des données : Findex", 'LOOKUPVALUE(meta_data_dates[label], meta_data_dates[key], "findex")', None,
     "Métadonnées", ""),
]


def _tag(*parts: str) -> str:
    """Stable lineage tags, so regenerating the model does not create noisy diffs."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "observatoire/" + "/".join(parts)))


def _dtype(s: pd.Series) -> str:
    k = s.dtype.kind
    if k == "b":
        return "boolean"
    if k in "iu":
        return "int64"
    if k == "f":
        return "double"
    if k == "M":
        return "dateTime"
    if str(s.dtype) in ("Int64", "Int32"):
        return "int64"
    if str(s.dtype) == "boolean":
        return "boolean"
    return "string"


def _q(name: str) -> str:
    return "'" + name.replace("'", "''") + "'" if any(c in name for c in " .:'()-/é") else name


def _table(name: str, df: pd.DataFrame) -> str:
    lines = [f"table {name}", f"\tlineageTag: {_tag(name)}", ""]
    for col in df.columns:
        dt = _dtype(df[col])
        lines += [f"\tcolumn {_q(col)}", f"\t\tdataType: {dt}"]
        if col in FORMATS:
            lines.append(f"\t\tformatString: {FORMATS[col]}")
        if (name, col) in SORT_BY:
            lines.append(f"\t\tsortByColumn: {SORT_BY[(name, col)]}")
        lines += [f"\t\tlineageTag: {_tag(name, col)}",
                  f"\t\tsummarizeBy: {'sum' if col in VOLUMES and dt in ('int64', 'double') else 'none'}",
                  f"\t\tsourceColumn: {col}", ""]
    lines += [
        f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
        f'\t\t\t\t    Source = Parquet.Document(File.Contents(DataFolder & "{name}.parquet"))',
        "\t\t\t\tin", "\t\t\t\t    Source", "",
    ]
    return "\n".join(lines)


def _measures_table() -> str:
    name = "_Mesures"
    lines = [f"table {name}", f"\tlineageTag: {_tag(name)}", ""]
    for m, dax, fmt, folder, desc in MEASURES:
        if desc:
            lines.append(f"\t/// {desc}")
        lines += [f"\tmeasure {_q(m)} = {dax}"]
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {_tag(name, m)}", ""]
    lines += [
        "\tcolumn Value", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {_tag(name, 'Value')}",
        "\t\tsummarizeBy: none", "\t\tisNameInferred", "\t\tsourceColumn: [Value]", "",
        f"\tpartition {name} = calculated", "\t\tmode: import", '\t\tsource = ROW("Value", BLANK())', "",
    ]
    return "\n".join(lines)


def build(data_folder: str) -> None:
    tables = {p.stem: pd.read_parquet(p) for p in sorted(DATA_DIR.glob("*.parquet"))}
    d = MODEL_DIR / "definition"
    (d / "tables").mkdir(parents=True, exist_ok=True)
    for old in (d / "tables").glob("*.tmdl"):
        old.unlink()
    (MODEL_DIR / "definition.pbism").write_text('{\n  "version": "4.2",\n  "settings": {}\n}\n', encoding="utf-8")
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n", encoding="utf-8")
    refs = "\n".join(f"ref table {_q(n)}" for n in ["_Mesures", *tables])
    (d / "model.tmdl").write_text(
        "model Model\n\tculture: fr-FR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: fr-FR\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
        f"{refs}\n\nref cultureInfo fr-FR\n", encoding="utf-8")
    (d / "cultures").mkdir(exist_ok=True)
    (d / "cultures" / "fr-FR.tmdl").write_text("cultureInfo fr-FR\n", encoding="utf-8")
    folder = data_folder.rstrip("\\/") + "\\"
    (d / "expressions.tmdl").write_text(
        f'expression DataFolder = "{folder}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {_tag('DataFolder')}\n", encoding="utf-8")
    for name, df in tables.items():
        (d / "tables" / f"{name}.tmdl").write_text(_table(name, df), encoding="utf-8")
    (d / "tables" / "_Mesures.tmdl").write_text(_measures_table(), encoding="utf-8")

    rel = []
    for many, one in RELATIONSHIPS:
        if (many, one) in ONE_SIDE_IS_MANY:
            # One typology group -> many provinces: the profile table is the one side.
            many, one = one, many
        mt, mc = many.split(".")
        ot, oc = one.split(".")
        rel += [f"relationship {_tag('rel', many, one)}", f"\tfromColumn: {_q(mt)}.{_q(mc)}",
                f"\ttoColumn: {_q(ot)}.{_q(oc)}", ""]
    (d / "relationships.tmdl").write_text("\n".join(rel), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-folder", default=str(DATA_DIR), help="absolute path of dashboard/data on this machine")
    args = ap.parse_args()
    build(args.data_folder)
    print(f"Semantic model written to {MODEL_DIR}")


if __name__ == "__main__":
    main()
