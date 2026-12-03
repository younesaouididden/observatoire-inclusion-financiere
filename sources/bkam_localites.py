"""Bank Al-Maghrib — tables by locality ("Répartition régionale").

Two series, both published as one PDF per period on bkam.ma:

1. BranchesDepositsCredits: number of branches, deposits and credits
   (thousand MAD) by locality. Monthly, 2014 and 2016 onwards (2015 is
   missing from the listing). Conventional banks only.
2. DepositAccounts: number and amount of deposit accounts by locality,
   by account type and residence. Annual (December), 2005-2024.
   Up to 2013 the series excludes Al Barid Bank -> break in 2014.

Licence: Charte de BAM sur la diffusion des données et statistiques,
section V (non-commercial reuse allowed; cite BAM and the copy date;
flag modifications with a non-liability clause). Raw PDFs are NOT
redistributed: this module downloads them on the user's machine.
"""

from __future__ import annotations

import re
from html import unescape
from urllib.parse import unquote, urljoin

from .base import RawFile, Source, fetch

BASE = "https://www.bkam.ma"
LISTING_BRANCHES = (
    BASE + "/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale/"
    "Ventilation-par-localites-des-guichets-des-depots-et-des-credits-par-decaissement-des-banques"
)
LISTING_ACCOUNTS = (
    BASE + "/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale/"
    "Ventilation-par-localites-des-comptes-de-depot-de-l-ensemble-des-banques"
)

ATTRIBUTION = "Source : Bank Al-Maghrib (bkam.ma), données téléchargées le {date}."
LICENCE = "Charte BAM sur la diffusion des données et statistiques (19/02/2024), section V"


def _list_downloads(listing_url: str) -> list[tuple[str, str]]:
    """Return (link text, absolute URL) for every /content/download/ link."""
    html = fetch(listing_url).decode("utf-8", "replace")
    links = re.findall(r'<a[^>]+href="([^"]*/content/download/[^"]+)"[^>]*>(.*?)</a>', html, re.S)
    out = []
    for href, text in links:
        text = re.sub(r"<[^>]+>", "", unescape(text)).strip()
        if text:
            out.append((text, urljoin(BASE, href)))
    return out


def _period_from_text(text: str) -> str | None:
    m = re.search(r"(\d{2})[- ](\d{4})\s*$", text)  # "... 12-2025"
    if m:
        return f"{m.group(2)}-{m.group(1)}"
    m = re.search(r"((?:19|20)\d{2})\s*$", text)  # "... décembre 2024"
    if m:
        return f"{m.group(1)}-12"
    return None


class BranchesDepositsCredits(Source):
    """Monthly branches/deposits/credits by locality. Keeps December by default."""

    source_id = "bkam_guichets_localites"
    licence = LICENCE
    attribution = ATTRIBUTION

    def __init__(self, months: tuple[str, ...] = ("12",), years: range = range(2016, 2026)):
        self.months = months
        self.years = years

    def files(self) -> list[RawFile]:
        out = []
        for text, url in _list_downloads(LISTING_BRANCHES):
            period = _period_from_text(text)
            if not period:
                continue
            year, month = int(period[:4]), period[5:]
            if year in self.years and month in self.months:
                out.append(RawFile(url=url, filename=f"guichets_localites_{period}.pdf", period=period))
        return sorted(out, key=lambda f: f.period)

    def extract(self) -> pd.DataFrame:
        """Rows for every locality, aggregate and annex locality, all years.

        kind: locality (>= 3 banks, code + amounts), annex (< 3 banks,
        branch count only, no code), subtotal / other / total (as printed).
        """
        frames = []
        for path in sorted(self.raw_dir.glob("guichets_localites_*.pdf")):
            period = path.stem.rsplit("_", 1)[-1]
            main, annex = cached_parse(path, parse_branches_pdf)
            annex = annex.assign(kind="annex", locality_code=None)
            df = pd.concat([main, annex], ignore_index=True)
            df["period"] = period
            df["year"] = int(period[:4])
            frames.append(df)
        out = pd.concat(frames, ignore_index=True)
        return out[["year", "period", "kind", "locality_code", "locality", "branches",
                    "deposits_kmad", "credits_kmad", "page"]]

    def validate(self, df: pd.DataFrame) -> None:
        checks = check_branches(df)
        failed = checks[~checks["ok"]]
        if len(failed):
            raise ValidationError("Branch tables:\n" + failed.to_string())


class DepositAccounts(Source):
    """Annual number/amount of deposit accounts by locality (December)."""

    source_id = "bkam_comptes_localites"
    licence = LICENCE
    attribution = ATTRIBUTION

    def __init__(self, years: range = range(2014, 2025)):
        self.years = years

    def files(self) -> list[RawFile]:
        out = []
        for text, url in _list_downloads(LISTING_ACCOUNTS):
            period = _period_from_text(text)
            if not period or int(period[:4]) not in self.years:
                continue
            ext = unquote(url).rsplit(".", 1)[-1].lower()
            out.append(RawFile(url=url, filename=f"comptes_localites_{period[:4]}.{ext}", period=period))
        return sorted(out, key=lambda f: f.period)

    def extract(self) -> pd.DataFrame:
        frames = []
        for path in sorted(self.raw_dir.glob("comptes_localites_*.pdf")):
            df = cached_parse(path, parse_accounts_pdf)
            df["year"] = int(path.stem.rsplit("_", 1)[-1])
            frames.append(df)
        out = pd.concat(frames, ignore_index=True)
        return out[["year", "folio", "account_type", "kind", "locality_code", "locality", "segment",
                    "n_accounts", "amount_kmad", "unreadable", "page"]]

    def validate(self, df: pd.DataFrame) -> None:
        checks = check_accounts(df)
        failed = checks[~checks["ok"]]
        if len(failed):
            raise ValidationError("Deposit account tables:\n" + failed.to_string())


# ---------------------------------------------------------------------------
# Extraction (phase 2)
# ---------------------------------------------------------------------------

import hashlib  # noqa: E402
import unicodedata  # noqa: E402

import pandas as pd  # noqa: E402
import pdfplumber  # noqa: E402

from .base import ROOT, ValidationError  # noqa: E402
from .pdf_utils import calibrate_edges, group_rows, parse_label, split_row, split_row_aligned  # noqa: E402

AGGREGATE_LABELS = {"SOUS-TOTAL": "subtotal", "SOUS TOTAL": "subtotal", "AUTRES LOCALITES": "other", "TOTAL": "total"}


def _aggregate_kind(name: str) -> str | None:
    key = unicodedata.normalize("NFKD", re.sub(r"\s*\(.*?\)\s*", "", name)).encode("ascii", "ignore").decode()
    key = key.strip().upper()
    return AGGREGATE_LABELS.get(key)


def parse_branches_pdf(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (main table rows incl. aggregates, annex of small localities)."""
    main, annex = [], []
    with pdfplumber.open(path) as pdf:
        for page_no, page in enumerate(pdf.pages, start=1):
            words = page.extract_words()
            heads = {w["text"]: w for w in words if w["text"] in ("Guichets", "dépôts", "crédits")}
            rows = group_rows(words)
            if len(heads) == 3:
                edges = [heads["Guichets"]["x1"], heads["dépôts"]["x1"], heads["crédits"]["x1"]]
                header_bottom = heads["Guichets"]["bottom"]
                for row in rows:
                    if row[0]["top"] <= header_bottom + 1 or row[0]["text"].startswith(("Heure", "(*)")):
                        continue
                    label, (n, dep, cred) = split_row(row, edges, max_dist=50)
                    if n is None:
                        continue
                    code, name = parse_label(label)
                    main.append({"page": page_no, "locality_code": code, "locality": name,
                                 "kind": _aggregate_kind(name) or "locality",
                                 "branches": n, "deposits_kmad": dep, "credits_kmad": cred})
            elif any(w["text"] == "Autres" for w in words[:6]) or (annex and not heads):
                for row in rows:
                    texts = [w["text"] for w in row]
                    if len(texts) < 2 or not texts[-1].isdigit() or texts[0] in ("Heure", "Localité"):
                        continue
                    annex.append({"page": page_no, "locality": " ".join(texts[:-1]), "branches": int(texts[-1])})
    return pd.DataFrame(main), pd.DataFrame(annex)


FOLIO_TYPES = {1: "cheque", 2: "current", 3: "savings", 4: "term", 5: "other", 6: "total"}
SEGMENTS = ["mad_resident", "mad_mre", "mad_other_nonresident",
            "fx_resident", "fx_mre", "fx_other_nonresident", "total"]


def parse_accounts_pdf(path) -> pd.DataFrame:
    """Long table: one row per (folio, locality, segment) with n_accounts and amount_kmad.

    Known PDF quirks handled here:
    - the "Total" row sometimes spills over to a page without header
      (2015, 2018-2020): the previous page's folio and columns are reused;
    - in a few aggregate rows the printed number overflows into the next
      column and the digits overlap (e.g. folio 6 total, Dec. 2022): such a
      row is kept with empty values and `unreadable=True`; it is never used
      as data, only skipped in the checks (sub-total + others is used instead).
    """
    out = []
    folio, edges = None, None
    with pdfplumber.open(path) as pdf:
        for page_no, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            m = re.search(r"^Foli\w*\s+(\d)", text, re.M)
            words = page.extract_words()
            heads = [w for w in words if w["text"] in ("Nombre", "Montant")]
            if m and len(heads) == 14:
                folio = int(m.group(1))
                heads.sort(key=lambda w: w["x0"])
                header_bottom = max(w["bottom"] for w in heads)
                edges = calibrate_edges([w for w in words if w["top"] > header_bottom], [w["x1"] for w in heads])
            elif re.search(r"^Fin folio", text, re.M) and edges is not None:
                header_bottom = 0.0  # spill-over page: reuse previous folio and columns
            else:
                continue  # annex pages (localities with < 3 banks) carry no amounts
            for row in group_rows(words):
                if row[0]["top"] <= header_bottom + 1:
                    continue
                first = row[0]["text"]
                if first.startswith(("Heure", "Fin", "(1)", "(2)")):
                    continue
                code, name = parse_label([w["text"] for w in row if not (w["text"].isdigit() and w["x1"] > edges[0] - 60)])
                kind = _aggregate_kind(name) or "locality"
                unreadable = False
                try:
                    label, values = split_row_aligned(row, edges)
                except ValueError as exc:
                    if kind == "locality":
                        raise ValueError(f"{path} page {page_no}: {exc}") from exc
                    values, unreadable = [None] * len(edges), True
                if all(v is None for v in values) and not unreadable:
                    continue
                if kind != "locality":
                    code = None  # aggregates repeat the last locality code (e.g. "715 Total")
                for i, seg in enumerate(SEGMENTS):
                    out.append({"page": page_no, "folio": folio, "account_type": FOLIO_TYPES[folio],
                                "locality_code": code, "locality": name, "kind": kind, "segment": seg,
                                "n_accounts": values[2 * i], "amount_kmad": values[2 * i + 1],
                                "unreadable": unreadable})
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Cache and quality checks
# ---------------------------------------------------------------------------

CACHE_DIR = ROOT / "data" / "interim"
PARSER_VERSION = "2026-12-02.1"  # bump to invalidate the cache when a parser changes


def cached_parse(path, parser):
    """Parse a PDF once; reuse the result while the PDF (sha256) and parser version are unchanged."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    stem = f"{path.stem}_{digest}_{PARSER_VERSION}"
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(CACHE_DIR.glob(f"{stem}*.parquet"))
    if files:
        res = [pd.read_parquet(f) for f in files]
        return res[0] if len(res) == 1 else tuple(res)
    res = parser(path)
    if isinstance(res, tuple):
        for i, r in enumerate(res):
            r.to_parquet(CACHE_DIR / f"{stem}_{i}.parquet", index=False)
    else:
        res.to_parquet(CACHE_DIR / f"{stem}.parquet", index=False)
    return res


def _row(check, year, expected, observed, tol=0):
    ok = expected is not None and observed is not None and abs(observed - expected) <= tol
    return {"check": check, "year": year, "expected": expected, "observed": observed, "tolerance": tol, "ok": bool(ok)}


def check_branches(df: pd.DataFrame) -> pd.DataFrame:
    """Totals = sum of parts, per year and per measure."""
    rows = []
    for year, d in df.groupby("year"):
        loc = d[d["kind"] == "locality"]
        agg = d[d["kind"].isin(["subtotal", "other", "total"])].set_index("kind")
        for col in ["branches", "deposits_kmad", "credits_kmad"]:
            rows.append(_row(f"somme(localités) = sous-total [{col}]", year,
                             int(agg.loc["subtotal", col]), int(loc[col].sum())))
            rows.append(_row(f"sous-total + autres = total [{col}]", year, int(agg.loc["total", col]),
                             int(agg.loc["subtotal", col] + agg.loc["other", col])))
        rows.append(_row("somme(annexe) = autres localités [branches]", year,
                         int(agg.loc["other", "branches"]), int(d.loc[d["kind"] == "annex", "branches"].sum())))
        rows.append(_row("codes localité uniques", year, 0, int(loc["locality_code"].duplicated().sum())))
        rows.append(_row("chaque localité a un code", year, 0, int(loc["locality_code"].isna().sum())))
    return pd.DataFrame(rows)


def check_accounts(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for year, d in df.groupby("year"):
        r = d[~d["unreadable"]].fillna({"n_accounts": 0, "amount_kmad": 0})
        for col in ["n_accounts", "amount_kmad"]:
            w = r.pivot_table(index=["folio", "kind", "locality"], columns="segment", values=col, aggfunc="sum")
            parts = w.drop(columns="total").sum(axis=1)
            rows.append(_row(f"6 segments = colonne Total, lignes en écart [{col}]", year, 0,
                             int((parts != w["total"]).sum())))
        tot = d[d["segment"] == "total"]
        for folio, f in tot.groupby("folio"):
            agg = f[f["kind"] != "locality"].set_index("kind")
            loc_sum = int(f.loc[f["kind"] == "locality", "n_accounts"].sum())
            has_sub = "subtotal" in agg.index
            if has_sub:
                rows.append(_row(f"folio {folio} : somme(localités) = sous-total [n_accounts]", year,
                                 int(agg.loc["subtotal", "n_accounts"]), loc_sum))
            total_row = agg.loc["total"] if "total" in agg.index else None
            if total_row is not None and not bool(total_row["unreadable"]):
                observed = int(agg.loc["subtotal", "n_accounts"] + agg.loc["other", "n_accounts"]) if has_sub else loc_sum
                rows.append(_row(f"folio {folio} : sous-total + autres = total [n_accounts]", year,
                                 int(total_row["n_accounts"]), observed))
        # folios 1-5 vs folio 6: BAM's own tables differ by a few accounts in some localities
        loc = tot[tot["kind"] == "locality"].pivot_table(
            index="locality", columns="folio", values="n_accounts", aggfunc="sum").fillna(0)
        f15, f6 = loc[[1, 2, 3, 4, 5]].sum(axis=1).sum(), loc[6].sum()
        rows.append(_row("somme folios 1-5 = folio 6 (écart relatif, tolérance 0,1 %)", year, 0.0,
                         round(abs(f15 - f6) / f6, 6), tol=0.001))
    return pd.DataFrame(rows)
