"""Run the whole pipeline in one command: python run_pipeline.py [--download-only] [--offline]

1. download(): raw files into raw/ (never modified, never published)
2. extract() + validate(): one tidy table per source in data/processed/
3. build the star schema (Parquet + DuckDB) and write the quality report
   docs/qualite_donnees.md from every automatic check.

Any failed check stops the build of the model, with the failing rows printed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys

import pandas as pd

from sources.base import PROCESSED_DIR, ROOT
from sources.bkam_comptes_bancaires import BankAccountStats, check_profile
from sources.bkam_localites import BranchesDepositsCredits, DepositAccounts, check_accounts, check_branches
from sources.datagov_implantation import BranchNetwork
from sources.findex import Findex2025Morocco
from sources.hcp_population import LegalPopulation2024

SOURCES = {
    "datagov": BranchNetwork(),
    "hcp": LegalPopulation2024(),
    "branches": BranchesDepositsCredits(),
    "accounts": DepositAccounts(),
    "profile": BankAccountStats(),
    "findex": Findex2025Morocco(),
}
OPTIONAL = {"findex"}  # manual download; the model is built without it


def write_quality_report(sections: dict[str, pd.DataFrame], alerts: pd.DataFrame | None = None) -> None:
    lines = [
        "# Contrôles qualité automatiques",
        "",
        f"Généré par `run_pipeline.py` le {dt.date.today().isoformat()}. Chaque ligne est un contrôle exécuté à chaque "
        "construction ; un seul échec arrête le pipeline.",
        "",
    ]
    for title, df in sections.items():
        n_ok = int(df["ok"].sum())
        lines += [f"## {title}", "", f"{n_ok} / {len(df)} contrôles réussis.", ""]
        cols = [c for c in df.columns if c != "ok"]
        lines.append("| " + " | ".join(cols) + " | OK |")
        lines.append("|" + " --- |" * (len(cols) + 1))
        for _, r in df.iterrows():
            vals = [str(r[c]).replace("|", "/") for c in cols]
            lines.append("| " + " | ".join(vals) + f" | {'oui' if r['ok'] else '**NON**'} |")
        lines.append("")
    if alerts is not None and len(alerts):
        lines += ["## Alertes de cohérence d'une année sur l'autre", "",
                  "Variations nationales de plus de 5 % et provinciales de plus de 25 % (provinces d'au moins "
                  "10 unités). Ce ne sont pas des erreurs d'extraction : chacune doit être expliquée avant "
                  "d'utiliser le chiffre (voir docs/extraction.md, section Ruptures).", ""]
        cols = list(alerts.columns)
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + " --- |" * len(cols))
        for _, r in alerts.iterrows():
            vals = [f"{r[c]:,.0f}".replace(",", " ") if c.startswith("valeur") else str(r[c]) for c in cols]
            lines.append("| " + " | ".join(vals) + " |")
        lines.append("")
    (ROOT / "docs" / "qualite_donnees.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--download-only", action="store_true")
    parser.add_argument("--offline", action="store_true", help="skip downloads, use the files already in raw/")
    args = parser.parse_args()

    tables: dict[str, pd.DataFrame] = {}
    failures = 0
    for key, src in SOURCES.items():
        name = src.source_id
        try:
            if not args.offline:
                paths = src.download()
                print(f"[download] {name}: {len(paths)} file(s)")
            if args.download_only:
                continue
            df = src.extract()
            src.validate(df)
            PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
            df.to_parquet(PROCESSED_DIR / f"{name}.parquet", index=False)
            tables[key] = df
            print(f"[ok] {name}: {len(df)} rows")
        except FileNotFoundError as exc:
            if key in OPTIONAL:
                print(f"[skip] {name}: {exc}")
            else:
                failures += 1
                print(f"[FAIL] {name}: {exc}")
        except Exception as exc:  # report every failure, keep going
            failures += 1
            print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
    if args.download_only:
        return 1 if failures else 0
    if failures:
        print("Model not built: fix the failures above first.")
        return 1

    from pipeline.build import build, check_model, save, yoy_alerts

    model = build(tables)
    model_checks = check_model(model, tables["branches"], tables["accounts"])
    write_quality_report({
        "Guichets, dépôts et crédits par localité (BAM)": check_branches(tables["branches"]),
        "Comptes de dépôt par localité (BAM)": check_accounts(tables["accounts"]),
        "Profil national (fiches BAM, saisie documentée)": check_profile(tables["profile"]),
        "Modèle en étoile (correspondances et totaux)": model_checks,
    }, yoy_alerts(model))
    if not model_checks["ok"].all():
        print(model_checks[~model_checks["ok"]].to_string())
        print("Model checks failed: see docs/qualite_donnees.md")
        return 1
    save(model)
    print(f"[model] {len(model)} tables -> data/processed/model/ and data/observatoire.duckdb")
    return 0


if __name__ == "__main__":
    sys.exit(main())
