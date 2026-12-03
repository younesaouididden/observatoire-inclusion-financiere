# Tableau de bord de l'observatoire (phase 5)

Le tableau de bord suit la note de synthèse ([resultats/phase4/note_de_synthese.md](../resultats/phase4/note_de_synthese.md)) : mêmes messages, mêmes chiffres, mêmes titres d'action. Il est construit en Power BI ; une version Streamlit, publique et sans compte, viendra ensuite sur les mêmes tables.

## Reconstruire

```bash
python run_pipeline.py --offline          # modèle de données (data/processed/model)
python notebooks/build_notebook.py        # résultats de la phase 3 (typologie, Findex)
python -m dashboard.export                # tables du tableau de bord (dashboard/data) + fonds de carte (dashboard/geo)
python -m dashboard.powerbi_model         # modèle sémantique Power BI (TMDL)
python -m dashboard.powerbi_report        # rapport Power BI (PBIR) : 5 pages, thème, fond de carte
```

`dashboard.export` s'arrête si un chiffre clé s'écarte de la note. Les valeurs attendues sont dans [resultats/phase4/chiffres_cles_note.csv](../resultats/phase4/chiffres_cles_note.csv) (taux de détention 2025, écart de genre, guichets, provinces sous-desservies, part de Casablanca-Settat dans les crédits…). Après une mise à jour des données : `python -m dashboard.export --skip-note-check`, puis mise à jour de la note et de ce fichier.

Ouvrir ensuite `dashboard/powerbi/Observatoire.pbip` dans Power BI Desktop, puis cliquer sur Actualiser pour recharger les tables. Le paramètre `DataFolder` (Transformer les données > Gérer les paramètres) contient le chemin absolu de `dashboard/data` : Power Query n'accepte pas de chemin relatif. Après un clonage ailleurs, relancer `python -m dashboard.powerbi_model` (il écrit le chemin du clone) ou passer `--data-folder <chemin>`.

Le rapport est écrit par le code : une modification faite à la main dans Power BI Desktop est écrasée au prochain `python -m dashboard.powerbi_report`. Pour la garder, la reporter dans `dashboard/powerbi_report.py`. Desktop retire aussi les lignes `$schema` en enregistrant ; le script les remet.

Contrôle facultatif du rapport avec l'outil de Microsoft (`npm install -g @microsoft/powerbi-report-authoring-cli`) : `powerbi-report-author validate dashboard/powerbi/Observatoire.pbip`.

Les dossiers `.pbi/` créés par Desktop (cache des données, réglages locaux) ne sont pas versionnés.

## Contenu

| Dossier | Contenu | Versionné |
| --- | --- | --- |
| `data/` | 27 tables Parquet d'indicateurs calculés (ratios, parts, agrégats régionaux et provinciaux, estimations du modèle Findex), métadonnées (dates des données, ruptures, sources) | oui |
| `geo/` | Contours des 12 régions et des 75 provinces et préfectures (TopoJSON), clés HCP | oui |
| `powerbi/` | Projet Power BI (`.pbip`) : modèle sémantique TMDL, rapport PBIR, thème `theme_observatoire.json` | oui, sauf `.pbi/` |
| `export.py`, `geo.py`, `powerbi_model.py`, `powerbi_report.py` | Code de production des trois dossiers ci-dessus | oui |

Aucune table BAM par localité ni microdonnée Findex n'est écrite dans `dashboard/` : seuls des indicateurs dérivés, publiés sous ODbL avec attribution (Bank Al-Maghrib, data.gov.ma, HCP, Banque mondiale, contributeurs OpenStreetMap). Voir [LICENCE_DONNEES.md](../LICENCE_DONNEES.md).

Quelques tables sont exportées pour la future version Streamlit mais ne sont pas encore utilisées par le rapport Power BI : `fact_province_year`, `fact_province_branch_change`, `fact_findex_rates`, `fact_findex_reasons`, `fact_findex_gender_by_activity`, `fact_profile_age` (toutes années), `fact_holding_rate_break`.

## Couleurs

Orange pour le groupe « provinces rurales sous-desservies » et pour les femmes, bleu pour les hommes et pour les autres séries, gris pour les références (diagonale d'égalité, point « ancienne base »). La carte de formes de Power BI ignore les couleurs fixées par valeur : elle colore les entrées de sa légende dans l'ordre des couleurs du thème. Le thème commence donc par le dégradé de la typologie (orange, puis bleus du plus clair au plus foncé), et tous les autres graphiques fixent leurs couleurs eux-mêmes.

## Pages

Chaque page affiche dans son en-tête la date des données qu'elle utilise et, en pied de page, les ruptures qui touchent ses séries.

### 1. Vue nationale : « La bancarisation progresse, mais le réseau d'agences recule »

- Indicateurs clés (`kpi_headlines`) : 62 % des adultes titulaires d'un compte actif (2025) ; 23 points d'écart hommes-femmes ; -1 076 guichets conventionnels depuis 2019 (5 331 en déc. 2025) ; 22 provinces rurales sous-desservies.
- Courbe du taux de détention 2018-2025 (`fact_holding_rate_basis`) : une ligne par dénominateur (projections HCP jusqu'en 2023, RGPH 2024 ensuite), non reliées, et le point 2024 recalculé sur l'ancienne base (54,6 %) : environ 3 des 4 points de hausse de 2024 viennent du changement de dénominateur.
- Courbe indice base 100 en 2016 : guichets, dépôts, crédits en dirhams courants (`fact_national_year`), 2015 absent.

### 2. Genre et âge : « L'écart entre hommes et femmes ne se réduit pas encore en points »

- Courbe des taux des hommes et des femmes 2018-2025 (`fact_profile_sex_long`) ; les années 2024 et 2025 portent un astérisque (nouveau dénominateur). Ratio femmes/hommes 0,59 → 0,68.
- Cartes : ratio femmes/hommes (0,68) ; part des femmes parmi les primo-bancarisés (49 % en 2025, contre 39 % des titulaires).
- Effets marginaux du Findex (`fact_findex_ame`) : à caractéristiques égales, -15 points pour les femmes, -17 pour les 15-24 ans ; effets non significatifs en gris ; intervalles de confiance dans les info-bulles.
- Taux par âge et par sexe 2025 (`fact_profile_age_long`) : écart maximal à 35-40 ans (33 points). Les taux par âge de 2023 et 2024 ne sont pas comparables (rupture).
- Femmes hors de la population active (`fact_findex_groups_long`) : 40 % des adultes, 30 % ont un compte, la moitié des adultes sans compte, comparées aux femmes actives et aux hommes ; intervalles de confiance dans les info-bulles.

### 3. Carte des provinces : « Un cinquième de la population vit dans des provinces rurales nettement sous-desservies »

- Carte des 75 provinces colorées par groupe de la typologie (`dim_province[typology_label]`, carte de formes avec `geo/provinces.topojson`, clé `province_code`).
- Tableau des groupes (`fact_typology_profile`) : 0,62 guichet et 284 comptes de résidents pour 10 000 et 1 000 habitants dans les provinces rurales, contre 1,49 et 715 au niveau national (déc. 2024, année de la typologie).
- Barres des 12 régions : guichets pour 10 000 habitants (déc. 2025), de 0,87 (Drâa-Tafilalet) à 2,08 (Oriental).
- Pied de page : Médiouna et Moulay Yacoub, classées rurales, sont périurbaines (sans elles : 20 provinces, 7,2 M d'habitants).

### 4. Accès physique : « Plus on passe du guichet au crédit, plus l'activité se concentre »

- Courbes de Lorenz des provinces (`fact_lorenz_provinces`) avec la diagonale d'égalité : guichets, comptes des résidents, dépôts, crédits ; Gini 0,32 / 0,31 / 0,53 / 0,76 (`fact_concentration`).
- Barres : part de Casablanca-Settat dans la population (21 %), les guichets (28 %), les comptes (28 %), les dépôts (38 %), les encours (42 %), les crédits (66 %), avec la réserve sur la localisation comptable des crédits.
- Barres : variation des guichets 2019-2025 par région (`fact_region_branch_change`), de -21 % (Casablanca-Settat) à +11 % (Dakhla-Oued Ed-Dahab).
- Tableau par région, avec un filtre par année (`fact_region_year`) : guichets pour 10 000 habitants, comptes et encours des résidents par habitant, crédits par habitant, part non résidente des comptes. Sans année choisie : 2025 pour les guichets et les crédits, 2024 pour les comptes.

### 5. Méthodologie et sources

- Sources et licences (`meta_sources`), dates des données (`meta_data_dates`), ruptures et absences (`meta_breaks`), limites (erreur écologique, localisation comptable, périmètre des banques conventionnelles, deux mesures de la détention, pas de causalité), avertissement Bank Al-Maghrib sur les données retraitées.
