# Observatoire de l'inclusion financière au Maroc

Où l'accès aux services bancaires reste-t-il le plus faible au Maroc, par province et par public (femmes, jeunes, ruraux), et où une extension du réseau ou une offre dédiée aurait-elle le plus d'impact ?

Le projet assemble les statistiques de Bank Al-Maghrib par localité (guichets, dépôts, crédits, comptes de dépôt), le recensement 2024 du HCP, le fichier des agences de data.gov.ma et les microdonnées du Global Findex 2025, puis en tire une typologie des 75 provinces, une analyse des écarts entre hommes et femmes et des recommandations.

## Livrables

| Livrable | Fichier |
| --- | --- |
| Note de synthèse (8 pages) | [resultats/phase4/note_de_synthese.pdf](resultats/phase4/note_de_synthese.pdf) ([Markdown](resultats/phase4/note_de_synthese.md)) |
| Tableau de bord Power BI (5 pages) | [dashboard/powerbi/Observatoire.pbip](dashboard/powerbi/Observatoire.pbip), mode d'emploi dans [dashboard/README.md](dashboard/README.md) |
| Résultats détaillés de l'analyse | [resultats/phase3/resultats_phase3.md](resultats/phase3/resultats_phase3.md), tables dans [resultats/phase3/tables/](resultats/phase3/tables/) |
| Notebook d'analyse exécuté | [notebooks/03_analyse.ipynb](notebooks/03_analyse.ipynb) (source relue : [notebooks/03_analyse.py](notebooks/03_analyse.py)) |
| Journal des décisions de méthode | [docs/decisions.md](docs/decisions.md) |

## Reproduire

Python 3.11 ou plus récent. Versions testées : [requirements-lock.txt](requirements-lock.txt).

```bash
pip install -r requirements.txt
python run_pipeline.py                      # télécharge dans raw/, extrait, contrôle, construit data/processed/model et data/observatoire.duckdb
python notebooks/build_notebook.py          # analyse : tables et figures de resultats/phase3, notebook exécuté
python -m dashboard.export                  # tables du tableau de bord (dashboard/data) et fonds de carte (dashboard/geo)
python -m dashboard.powerbi_model           # modèle sémantique Power BI, pointé sur le dossier dashboard/data de ce clone
python -m dashboard.powerbi_report          # rapport Power BI : 5 pages
python resultats/build_pdf.py resultats/phase4/note_de_synthese.md   # PDF de la note (Edge, Chrome ou Chromium)
python -m pytest
```

- `python run_pipeline.py --offline` reconstruit sans retélécharger.
- Le fichier Findex se télécharge à la main, après acceptation des conditions de la Banque mondiale : voir `sources/findex.py`. Sans lui, le modèle de données se construit, mais pas le volet Findex de l'analyse.
- `python -m dashboard.export` vérifie que le tableau de bord montre les chiffres de la note ([resultats/phase4/chiffres_cles_note.csv](resultats/phase4/chiffres_cles_note.csv)). Après une mise à jour des données, lancer `python -m dashboard.export --skip-note-check`, puis mettre à jour la note et ce fichier.
- Power BI ne connaît pas les chemins relatifs : `python -m dashboard.powerbi_model` écrit le chemin absolu du dossier `dashboard/data` du clone dans le paramètre `DataFolder`. Le relancer après avoir cloné le dépôt ailleurs.
- Sans les fichiers sources (dossier `raw/`), les tests d'extraction sont ignorés ; les autres tests tournent sur les données versionnées.
- Les tests tournent aussi sur GitHub à chaque push (`.github/workflows/tests.yml`).

## Sources, ruptures et limites

Catalogue : [docs/sources.md](docs/sources.md). Méthode d'extraction, ruptures et modèle : [docs/extraction.md](docs/extraction.md). Contrôles automatiques : [docs/qualite_donnees.md](docs/qualite_donnees.md).

Points à garder en tête : 2015 absent des tableaux de guichets ; changement de dénominateur du taux de détention BAM en 2024 (environ 3 des 4 points de hausse de cette année-là) ; ratios par habitant et non par adulte (pas de population de 15 ans et plus par province) ; comptes, dépôts et crédits rattachés au guichet et non au domicile ; banques conventionnelles seulement.

## Licences

- Code : MIT ([LICENSE](LICENSE)).
- Indicateurs publiés (`dashboard/data`, `dashboard/geo`, `resultats/phase3/tables`) : ODbL 1.0, avec attribution à Bank Al-Maghrib, au HCP, à la Banque mondiale, à data.gov.ma et aux contributeurs OpenStreetMap ([LICENCE_DONNEES.md](LICENCE_DONNEES.md)).
- Chiffres nationaux de Bank Al-Maghrib saisis depuis ses fiches annuelles (`data/manual/bkam_profil_national.csv`) : cités avec leur source, hors ODbL, soumis à la Charte de diffusion de BAM.
- Ne sont pas publiés : les fichiers sources bruts, les tables BAM par localité et les microdonnées Findex. Le pipeline retélécharge les sources depuis les sites officiels.
