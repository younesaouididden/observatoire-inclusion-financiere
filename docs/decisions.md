# Journal des décisions

## 2 décembre 2026 : point de validation 2 (décisions de Younes)

### D1. Série principale des comptes de dépôt : chèques, courants, épargne et terme (folios 1 à 4)

- **Décision :** l'indicateur principal est `deposit_accounts_core` (et `deposit_accounts_core_per_1000`). Il additionne les comptes chèques, courants, sur carnet (épargne) et à terme. Le total BAM (folio 6) reste disponible sous `deposit_accounts`, pour information.
- **Pourquoi :** le folio 5 « Autres comptes créditeurs de la clientèle » passe de 0,89 à 4,21 millions de comptes entre décembre 2021 et décembre 2022 (×4,8). La hausse se concentre à Casablanca (+43 % de comptes au total). Ce saut ne correspond à aucune évolution de l'activité : c'est très probablement un changement de périmètre dans la déclaration BAM. Avec le folio 5, toute tendance 2021-2022 serait faussée. Sans lui, l'alerte de cohérence sur Casablanca en 2022 disparaît.
- **Ce que la série principale perd :** le folio 5 représente 3 à 9 % des comptes selon l'année (17 % en 2024 avec le saut). À mentionner dans la note et le dashboard.

### D2. Population de 15 ans et plus par province : non incluse pour l'instant

- **Règle fixée :** une donnée est incluse si elle est complète et si on peut l'extraire de façon reproductible. Sinon, on documente pourquoi.
- **Constat :** la part des moins de 15 ans par province, par milieu et par sexe n'est publiée que dans le tableau de bord interactif des résultats du RGPH 2024 (resultats2024.rgphapps.ma, outil Apache Superset). Ce site ne propose aucun fichier téléchargeable (Excel ou CSV) équivalent au fichier de population légale. Le seul moyen d'automatiser serait d'interroger l'interface technique interne du tableau de bord. Ce n'est pas un canal de diffusion prévu pour le public, et nous ne l'utilisons pas.
- **Conséquence :** les ratios sont calculés **par habitant** (population légale RGPH 2024), pas par adulte. Les comparaisons entre provinces restent valables à structure d'âge comparable. Les provinces les plus jeunes (part plus forte des moins de 15 ans) sont légèrement désavantagées par ce dénominateur.
- **Pour lever la limite :** un export manuel depuis le tableau de bord (menu de téléchargement d'un graphique, s'il est proposé), enregistré dans `raw/` et décrit dans `docs/sources.md`, ou une publication HCP en fichier. Le pipeline pourra alors calculer les ratios par adulte sans autre changement de méthode.

### D3. Versionnement : `data/manual/` est versionné en entier

- **Contenu :** `bkam_profil_national.csv` (181 valeurs nationales saisies depuis les fiches BAM, avec leur origine) et `locality_overrides.csv` (1 correspondance localité → province justifiée).
- **Pourquoi :** ces fichiers sont des données d'entrée du pipeline qui ne peuvent pas être retéléchargées. Sans eux, le pipeline n'est pas reproductible. Ce sont des agrégats nationaux, cités avec l'attribution BAM. Ce ne sont pas des tables BAM brutes.
- **Ce qui reste hors de Git :** `raw/` (PDF et fichiers sources, conditions BAM et Banque mondiale), `data/interim/`, `data/processed/` (tables BAM par localité) et la base DuckDB. Tout cela est reconstruit par `python run_pipeline.py`.

## 2 décembre 2026 : corrections après la revue critique (points bloquants E1 à E4)

La revue indépendante du code et de la méthode a relevé quatre points qui touchaient des chiffres ou des phrases de la note de phase 4. Chacun est corrigé ci-dessous, dans le code, dans `resultats/phase3/` et dans `resultats/phase4/`.

### D4. Ratios par habitant des comptes et des encours : résidents seulement (E2)

- **Constat :** le numérateur des comptes par habitant comptait tous les segments (résidents, MRE, autres non-résidents) alors que le dénominateur est la population résidente. En 2024, les non-résidents détiennent 35 % des comptes à Driouch, 24 % à Al Hoceima et Nador, 22 % à Berkane, 21 % à Fquih Ben Salah, 20 % à Taourirt.
- **Décision :** nouvelles séries `deposit_accounts_core_resident` et `deposit_accounts_core_resident_amount_kmad` (segments `mad_resident` + `fx_resident`, folios 1 à 4) dans `pipeline/build.py`, avec leurs ratios par habitant. Elles remplacent les comptes et les dépôts tous déposants dans la typologie (`analysis/territory.py`, `TYPOLOGY_FEATURES`) et dans les ratios par habitant de la note. La part non résidente (en comptes et en encours) est gardée à part comme variable descriptive. Les dépôts et crédits du tableau des guichets ne sont pas ventilés par résidence : ils restent utilisés pour les parts et la concentration, pas pour les ratios par habitant de la typologie.
- **Ce qui a bougé :**
  - Typologie : 4 provinces sur 73 changent de groupe (Béni Mellal et Tarfaya : intermédiaires → pôles urbains ; Midelt et Taroudannt : rurales sous-desservies → intermédiaires). Les provinces du Rif et de l'Oriental ne changent pas de groupe. Le groupe « rurales sous-desservies » passe de 23 provinces, 8,7 M d'habitants (24 %) à 21 provinces, 7,5 M (20 %) ; 0,63 guichet pour 10 000 hab. (2,4 fois moins que la moyenne, au lieu de 2,3) et 284 comptes de résidents pour 1 000 hab. contre 715 au niveau national (2,5 fois moins, inchangé).
  - Oriental : premier pour les comptes par habitant tous déposants (1 042), deuxième une fois les non-résidents exclus (834, derrière Casablanca-Settat, 970). L'encours des comptes de ses résidents (22 700 MAD par habitant) est sous la moyenne nationale (27 200). Les non-résidents y détiennent 20 % des comptes et 48 % des encours : la lecture « réseau de collecte de l'épargne des MRE » est renforcée, la lecture « région la plus bancarisée » est retirée.
- **Choix de k :** avec les nouvelles variables, l'accord k-means/Ward n'est plus maximal à k = 4 (0,58, contre 0,80 à k = 3). Ce critère compare deux méthodes et ne mesure pas la stabilité ; `choose_k` calcule désormais une stabilité par bootstrap (200 rééchantillonnages des provinces). k = 4 reste le plus stable (ARI médian 0,76, premier quartile 0,63 ; k = 3 : 0,62 et 0,43 ; k = 2 : 0,77 mais premier quartile 0,22). k = 4 est conservé.

### D5. Taux de détention BAM 2024 : définition du numérateur et mesure de la rupture (E1)

- **Constat de la revue :** le taux 2024 (58 %) ne se reproduisait pas avec 16,50 M de titulaires et 26,8 M d'adultes, et le texte donnait 28,2 M comme dénominateur 2023 (c'est la projection pour 2024 ; le dénominateur 2023 est 27,8 M).
- **Vérification dans les fiches BAM (p. 2, 2022 à 2025) :** le taux est défini comme le nombre de personnes résidentes ayant au moins un compte bancaire **actif**, rapporté à la population adulte résidente. Ce numérateur (15,0 M en 2023, 15,4 M en 2024, 16,5 M en 2025, indicateur `resident_holders_active`, déjà saisi) n'est pas le nombre de titulaires de la page 1 (`holders_pp_moroccan_resident`, tous comptes, 16,50 M en 2024), utilisé à tort dans le texte et dans la revue. Avec le bon numérateur, chaque taux publié se recalcule : 2020 53,2 % (publié 53), 2022 52,9 (53), 2023 54,0 (54), 2024 57,5 (58).
- **Rupture :** sur l'ancienne base (projection 2024 de 28,2 M, citée par BAM), le taux 2024 serait de 54,6 %. Environ 2,9 des 3,5 points de hausse 2023-2024 viennent donc du dénominateur. BAM l'écrit elle-même (« cette évolution s'explique principalement » par le RGPH, fiche 2024 p. 2). La phrase de la note est conservée, chiffrée (« environ 3 points »).
- **Changements :** ligne `adult_population_15plus_projection` (2024, 28,2 M) ajoutée dans `data/manual/bkam_profil_national.csv` ; contrôle « taux publié ≈ titulaires actifs / population adulte, ± 1 point » ajouté à `check_profile` (`sources/bkam_comptes_bancaires.py`) ; fonction `rate_break` dans `analysis/profile.py` et table `resultats/phase3/tables/holding_rate_break_2024.csv` ; 28,2 → 27,8 M pour 2023 corrigé dans le notebook, `resultats_phase3.md` et `docs/extraction.md`.

### D6. Écart de genre : mesuré depuis 2018, rattrapage lu dans le ratio femmes/hommes (E4)

- **Constat :** l'écart vaut 23, 25, 27, 26, 24, 25, 24, 23 points de 2018 à 2025. Le « recul d'environ un point par an » partait du pic de 2020 ; depuis 2018, la pente est de -0,15 point par an. Les taux sont publiés arrondis à l'entier (écart connu à environ 1 point près), et le changement de dénominateur de 2024 gonfle aussi l'écart en points.
- **Décision :** la série entière 2018-2025 est montrée ; le rattrapage est mesuré par le ratio femmes/hommes (0,59 en 2018, 0,68 en 2025), insensible à un dénominateur commun ; l'extrapolation « une quinzaine d'années pour passer sous 10 points » est retirée. Verdict de H3 : « partiellement validée » (supérieur à 20 points : oui ; baisse en points : non ; rattrapage en ratio : oui). Titre de la figure 5 changé.

### D7. Quatre affirmations de la note retirées ou requalifiées (E3)

- « L'éducation et le revenu comptent plus que la distance » → « l'éducation compte plus que la distance » ; le revenu n'a pas d'effet significatif (aucun quintile ne se distingue de Q1).
- « Vivre en milieu rural n'a plus d'effet propre » → « effet non détectable (-1 point, IC -9 à +6) ; l'échantillon ne permet pas d'exclure un effet de quelques points ».
- « Les caractéristiques observées n'expliquent qu'un quart de l'écart » et « le reste passe surtout par l'activité » → retirés. L'effet à caractéristiques égales vaut environ les trois quarts de l'écart brut ; aucune décomposition (Fairlie, Oaxaca-Blinder) n'a été faite, donc aucune attribution à l'emploi. La note le dit.
- « Les provinces rurales cumulent les deux handicaps : peu de guichets et une population moins diplômée » → retirée : le projet n'a pas de données d'éducation par province. La note le dit.

### D8. Points non bloquants de la revue traités le 2 décembre 2026

- **Typologie sur les 75 provinces.** Aousserd et Moulay Yacoub (seulement des localités de moins de 3 banques, donc sans dépôts, crédits ni comptes ventilés) étaient exclues, ce qui retirait la province la moins équipée du pays. Elles sont désormais rattachées comme unités supplémentaires (`assign_supplementary` dans `analysis/territory.py`) : groupe au centre le plus proche sur les guichets par habitant et la part urbaine, standardisés comme pour les 73 provinces classées, sans déplacer les centres. Moulay Yacoub rejoint le groupe 4, Aousserd le groupe 3. Groupe « rurales sous-desservies » : 22 provinces, 7,7 M d'habitants (21 %), 0,62 guichet pour 10 000 hab.
- **Femmes hors de la population active.** La recommandation 2 visait ce groupe sans l'estimer. Ajouts dans `analysis/determinants.py` : `group_profile` (taux, part des adultes, part des adultes sans compte, par sexe × activité, IC bootstrap) et `gender_by_activity` (logit avec interaction femme × hors population active). Résultat : 40 % des adultes, taux de détention de 30 %, la moitié des adultes sans compte ; écart de genre à caractéristiques égales de -17 points hors population active contre -12 chez les actifs, différence non significative (p = 0,47). La cible se justifie par le volume, pas par un effet propre de l'inactivité.
- **Crédit.** La réserve « crédits comptabilisés au guichet qui les accorde » est remontée dans la synthèse de la note et à côté du crédit par habitant.
- **Stabilité de k = 4.** Formulation corrigée : même ARI médian que k = 2 (0,76), mais premier quartile nettement plus élevé (0,63 contre 0,22).

## 2 décembre 2026 : destinataire de la note (décision de Younes)

### D9. Recommandations à double lecture : Bank Al-Maghrib et banque commerciale

- **Décision :** le destinataire de la note reste Bank Al-Maghrib, mais chaque recommandation est déclinée en deux volets : « Pour Bank Al-Maghrib » (quoi fixer, suivre, publier) et « Pour une banque » (où se trouve la clientèle mal servie, comment l'atteindre).
- **Pourquoi :** les deux lectures reposent sur les mêmes constats, et l'objectif du régulateur ne sera atteint que si les banques y trouvent un intérêt. Cela montre aussi les deux postures visées (régulateur, banque).
- **Chiffre ajouté :** environ 11,4 millions d'adultes résidents sans compte actif en 2024 (26,8 M d'adultes, 15,4 M titulaires d'un compte actif, fiche BAM 2024 p. 2).

## 3 décembre 2026 : seconde revue d'ensemble

### D10. Corrections avant publication (note, tableau de bord, reproductibilité)

- **Fermetures de guichets.** La note disait que les fermetures touchaient surtout les zones rurales. C'est l'inverse : entre 2019 et 2025, les métropoles et les pôles urbains concentrent 75 % des 1 076 fermetures (-22 % et -16 %), les provinces rurales sous-desservies perdent 57 guichets (-11 %). Les régions les plus denses en 2019 reculent le plus (corrélation de rang -0,62). Nouvelles tables `branches_change_2019_2025_typology.csv` et `branches_change_2019_2025_largest_drops.csv` ; constat 4 de `resultats_phase3.md` et §1.3 de la note réécrits.
- **Provinces périurbaines.** Médiouna et Moulay Yacoub (périphéries de Casablanca et de Fès) sont dans le groupe « rurales sous-desservies » par leurs ratios, mais leurs habitants utilisent les guichets de la ville voisine. Les chiffres du groupe sont donnés avec et sans elles (sans : 20 provinces, 7,2 M d'habitants, 0,63 guichet pour 10 000 hab., 284 comptes de résidents pour 1 000 hab.) ; la recommandation 1 vise les 20. Table `rural_group_without_periurban_2024.csv`.
- **Oriental.** « La région finance peu » est requalifié : le crédit y est comptabilisé au guichet qui l'accorde, la comparaison se fait en crédit par habitant et en rapport crédits/dépôts, avec cette réserve.
- **Élasticité à la population.** Calculée sur les comptes des résidents (D4), plus sur tous les déposants : 1,12 (IC 0,96 à 1,28).
- **Villes.** La table publiée ne garde que le ratio guichets pour 10 000 habitants (1 décimale) ; la population communale RGPH n'est plus recopiée.
- **Tableau de bord.** Taux de détention montré sur ses deux bases (projections HCP jusqu'en 2023, RGPH 2024 ensuite) avec le point 2024 recalculé sur l'ancienne base (54,6 %) ; années après la rupture marquées d'un astérisque ; IC des effets marginaux en info-bulle ; nouveau visuel « femmes hors de la population active » ; couleurs de la carte alignées sur la typologie (le visuel de carte ignore les couleurs par valeur, l'ordre des couleurs du thème suit donc l'ordre de la légende) ; mention des dirhams courants, de l'attribution OpenStreetMap et de la non-responsabilité de Bank Al-Maghrib.
- **Chiffres clés.** Les valeurs attendues par le contrôle de l'export sont dans `resultats/phase4/chiffres_cles_note.csv` (plus dans le code). Après une mise à jour des données : `python -m dashboard.export --skip-note-check`, puis mettre à jour la note et ce fichier.
- **Licences et reproductibilité.** `LICENSE` (MIT, code) et `LICENCE_DONNEES.md` (ODbL, indicateurs, attribution BAM et data.gov.ma, clause de non-responsabilité) ; README réécrit avec la reconstruction complète ; `requirements-lock.txt` (versions de la machine de référence) ; tests ajoutés (`tests/test_publication.py`) et intégration continue GitHub Actions (`.github/workflows/tests.yml`).

### D11. Vérification finale avant publication (décision de Younes : historique git conservé)

- **Note.** L'écart de genre de 2025 (23 points) est relevé d'environ un point par le changement de dénominateur de 2024 (les deux taux augmentent d'environ 5 %, 28,2 / 26,8) : la note le dit au §1.4 (de l'ordre de 22 points à base constante). Mention interne « version révisée après deux revues » retirée de l'en-tête. Le PDF porte le titre de la note dans ses propriétés (`resultats/build_pdf.py`).
- **Tableau de bord.** Titre du graphique des tendances aligné sur la période de la note et de la carte KPI (2019-2025 : guichets -17 %, dépôts +44 %, crédits +33 %) ; étiquette du point 2024 sur l'ancienne base masquée (elle s'échangeait visuellement avec celle du point RGPH) et légendes des bases raccourcies ; visuel « femmes hors de la population active » passé en colonnes (étiquettes superposées en barres) ; notes de bas de page ramenées à une ligne (contrôle à la génération : 250 caractères au plus).
- **Licences.** `LICENCE_DONNEES.md` précise que l'ODbL ne lève pas les conditions de la Charte BAM pour un usage commercial, et que `data/manual/bkam_profil_national.csv` (chiffres nationaux BAM cités tels quels) n'est pas sous ODbL.
