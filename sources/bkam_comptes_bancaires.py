"""Bank Al-Maghrib — "Statistiques sur les comptes bancaires" (Centrale des comptes bancaires).

One annual PDF (December) per year, 2020-2025, plus the methodology note
(July 2021). National level only: account holders by gender, age group,
holder category, number of accounts per person, first-time account holders.
No territorial breakdown (only residence: Morocco / abroad).

Values by age group are only drawn as charts in several years: they are
entered by hand in data/manual/ with their origin flagged (see
docs/extraction.md), never mixed silently with text-extracted values.

Series break: from the 2024 edition, the adult population denominator is
the RGPH 2024 census instead of HCP projections.

Licence: Charte BAM sur la diffusion des données et statistiques, section V.
Raw PDFs are NOT redistributed.
"""

from __future__ import annotations

import re
from html import unescape
from urllib.parse import unquote, urljoin

from .base import RawFile, Source, fetch

BASE = "https://www.bkam.ma"
LISTING = BASE + "/Statistiques/Statistiques-sur-le-secteur-bancaire/Statistiques-sur-les-comptes-bancaires"

LICENCE = "Charte BAM sur la diffusion des données et statistiques (19/02/2024), section V"
ATTRIBUTION = "Source : Bank Al-Maghrib, Statistiques sur les comptes bancaires, téléchargé le {date}."


def _links(html: str) -> list[str]:
    return [urljoin(BASE, unescape(h)) for h in re.findall(r'href="([^"]*/content/download/[^"]+\.pdf)"', html)]


class BankAccountStats(Source):
    source_id = "bkam_comptes_bancaires"
    licence = LICENCE
    attribution = ATTRIBUTION

    def files(self) -> list[RawFile]:
        html = fetch(LISTING).decode("utf-8", "replace")
        out = []
        for url in _links(html):
            name = unquote(url).rsplit("/", 1)[-1]
            if "thodologie" in name:
                out.append(RawFile(url=url, filename="methodologie_2021-07.pdf", period="2021-07"))
                continue
            m = re.search(r"(20\d{2})", name)
            if m:
                out.append(RawFile(url=url, filename=f"stat_comptes_{m.group(1)}.pdf", period=f"{m.group(1)}-12"))
        return sorted(out, key=lambda f: f.period)

    # -- extraction ---------------------------------------------------------
    # The factsheets are 2 pages of prose and charts: there is no table to
    # parse reliably, so values are entered once in data/manual/ with their
    # origin (pdf_text or chart_label), edition and page, and checked here.

    def extract(self):
        import pandas as pd

        from .base import ROOT

        df = pd.read_csv(ROOT / "data" / "manual" / "bkam_profil_national.csv")
        missing = {f"stat_comptes_{e}.pdf" for e in df["edition"].unique()} - {p.name for p in self.raw_dir.glob("*.pdf")}
        if missing:
            from .base import ValidationError

            raise ValidationError(f"Factsheets cited but not downloaded: {sorted(missing)}")
        return df

    def validate(self, df) -> None:
        from .base import ValidationError

        checks = check_profile(df)
        failed = checks[~checks["ok"]]
        if len(failed):
            raise ValidationError("Profil national :\n" + failed.to_string())


def check_profile(df):
    import pandas as pd

    rows = []

    def add(check, ok, detail=""):
        rows.append({"check": check, "ok": bool(ok), "detail": detail})

    rate = df[df["indicator"] == "holding_rate"]
    add("taux entre 0 et 100", rate["value"].between(0, 100).all())
    tot = rate[rate["age_group"] == "all"].pivot_table(index="year", columns="sex", values="value")
    add("taux global compris entre femmes et hommes", ((tot["female"] <= tot["all"]) & (tot["all"] <= tot["male"])).all(),
        tot.to_dict("index").__repr__())
    # chart labels vs the values quoted in the text (same edition)
    for year, sex, age, quoted in [(2024, "male", "25-30", 82), (2024, "female", "60+", 56),
                                   (2025, "male", "25-30", 85), (2025, "female", "60+", 62)]:
        v = rate[(rate["year"] == year) & (rate["sex"] == sex) & (rate["age_group"] == age)]["value"]
        add(f"graphique = texte : {year} {sex} {age} = {quoted} %", len(v) == 1 and v.iloc[0] == quoted)
        by_age = rate[(rate["year"] == year) & (rate["sex"] == sex) & (rate["age_group"] != "all")]
        add(f"{year} {sex} : la tranche citée est bien le maximum du graphique", by_age["value"].max() == quoted)
    # Holding rate = holders of at least one ACTIVE account / adult population (BAM definition, sheets
    # 2022-2025 p. 2). Both inputs are rounded to 0.1 M in the text: tolerance of 1 point.
    ind = df[(df["sex"] == "all") & (df["age_group"] == "all")].pivot_table(index="year", columns="indicator", values="value")
    for year in ind.index:
        act, den = ind.loc[year].get("resident_holders_active"), ind.loc[year].get("adult_population_15plus")
        pub = ind.loc[year].get("holding_rate")
        if pd.notna(act) and pd.notna(den) and pd.notna(pub):
            add(f"{year} : taux publié ≈ titulaires actifs / population adulte (± 1 pt)", abs(act / den * 100 - pub) <= 1,
                f"{act} / {den} = {act / den * 100:.1f} % vs {pub} %")
    # 4 categories add up to the total BAM prints (2021, 2022) and to the rounded figure in the text
    hold = df[df["indicator"] == "holders_pp_total"].set_index("year")["value"]
    add("PP titulaires 2021 = 16 888 648 (total imprimé)", hold.get(2021) == 16_888_648)
    add("PP titulaires 2022 = 16 548 071 (total imprimé)", hold.get(2022) == 16_548_071)
    for year, millions in [(2022, 16.5), (2023, 17.4), (2024, 18.5), (2025, 19.3)]:
        # 2025: the 4 categories add up to 19.24 M while the text says 19.3 M (BAM tables differ, see below)
        add(f"PP titulaires {year} ≈ {millions} M (texte, ± 0,06 M)", abs(hold.get(year, 0) / 1e6 - millions) <= 0.06,
            f"{hold.get(year, 0):,.0f}")
    # distribution by number of accounts vs category total: BAM's two tables differ
    # (2024: 493 persons; 2025: 9 817 persons, 0.05 %) -> tolerance 0.1 %, documented
    for year in (2024, 2025):
        n = df[(df["year"] == year) & df["indicator"].str.match(r"holders_pp_with_")]["value"].sum()
        add(f"{year} : somme par nombre de comptes ≈ total PP (écart < 0,1 %)", abs(n - hold[year]) / hold[year] < 1e-3,
            f"{n:,.0f} vs {hold[year]:,.0f}")
    out = pd.DataFrame(rows)
    return out
