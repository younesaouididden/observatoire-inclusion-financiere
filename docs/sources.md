# Catalogue des sources

Dernière vérification : 2 décembre 2026. Méthode d'extraction et contrôles : [extraction.md](extraction.md), [qualite_donnees.md](qualite_donnees.md). Les dates de téléchargement exactes de chaque fichier sont enregistrées automatiquement dans `raw/<source>/manifest.json` (URL, date, taille, SHA-256).

| Source | Module | Contenu | Format | Fréquence et période | Licence |
| --- | --- | --- | --- | --- | --- |
| data.gov.ma : [Détail implantation bancaire](https://data.gov.ma/data/fr/dataset/detail-implantation-bancaire-au-31-decembre-2022) | `datagov_implantation` | Un guichet par ligne : région, province (2025), localité, banque, catégorie, code, adresse | XLSX | 31/12/2022 et 31/12/2025 | ODbL 1.0 |
| BAM : [Guichets, dépôts et crédits par localités](https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale/Ventilation-par-localites-des-guichets-des-depots-et-des-credits-par-decaissement-des-banques) | `bkam_localites.BranchesDepositsCredits` | Par localité : nombre de guichets, dépôts, crédits (milliers de DH), banques conventionnelles | PDF texte | Mensuelle ; 2014 et 2016 à 06/2026. On garde décembre 2016-2025 | Charte BAM, section V |
| BAM : [Comptes de dépôt par localités](https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale/Ventilation-par-localites-des-comptes-de-depot-de-l-ensemble-des-banques) | `bkam_localites.DepositAccounts` | Par localité : nombre et montant des comptes, par type et par résidence | PDF (2010+), XLS (2005-2009) | Annuelle (décembre) ; 2005-2024. On garde 2014-2024 | Charte BAM, section V |
| HCP : [Population légale RGPH 2024](https://www.hcp.ma/Population-legale-du-Royaume-du-Maroc-repartie-par-regions-provinces-et-prefectures-et-communes-selon-les-resultats-du_a3974.html) | `hcp_population` | Population, ménages, Marocains et étrangers par région, province, commune | XLSX | Recensement de septembre 2024 | À vérifier (citation HCP) |
| Banque mondiale : [Global Findex 2025, Maroc](https://microdata.worldbank.org/index.php/catalog/7949) | `findex` | Microdonnées individuelles, 1 014 répondants de 15 ans et plus, 199 variables (22 conservées) | Export CSV, déposé à la main dans `raw/findex/MAR_2024_FINDEX_v02_M_CSV/` ; lu en Python pur (pandas) | Enquête 2024 | Conditions Microdata Library : pas de redistribution |
| BAM : [Statistiques sur les comptes bancaires](https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Statistiques-sur-les-comptes-bancaires) | `bkam_comptes_bancaires` | Taux de détention par genre et âge, titulaires par catégorie, primo-bancarisés, nombre de comptes par personne ; note méthodologique (juillet 2021) | PDF annuels (2 pages, graphiques en images) ; valeurs saisies dans `data/manual/` avec leur origine | Annuelle, décembre 2020-2025 (taux 2018-2019 repris de l'édition 2020) | Charte BAM, section V |

## Ruptures et absences à mentionner partout

Liste complète et conséquences : [extraction.md](extraction.md#5-ruptures-et-limites-à-signaler-dans-toute-analyse).

- **2015** : absent de la liste des tableaux mensuels par localités.
- **Avant 2014** : les comptes de dépôt par localité excluent Al Barid Bank.
- **2024** : passage au dénominateur RGPH 2024 dans les statistiques BAM sur les comptes (saut du taux de détention).
- **Banques participatives** : absentes du tableau mensuel par localités (5 331 guichets conventionnels en décembre 2025, contre 5 550 guichets au total dans le fichier data.gov.ma).
- **Province** : absente du fichier data.gov.ma 2022, présente en 2025.
- **Comptes ≠ personnes** : les comptes sont rattachés à la localité du guichet, pas au domicile du titulaire.

## Points ouverts

- Population de 15 ans et plus par province : non incluse, faute de fichier téléchargeable (seulement un tableau de bord interactif). Voir la décision D2 dans [decisions.md](decisions.md).
- Conditions de réutilisation des données HCP : à vérifier.

## Règle de publication (validée le 2 décembre 2026)

On publie nos indicateurs (province, région, année) sous ODbL, avec l'attribution BAM et data.gov.ma, la date de téléchargement et une clause indiquant que BAM n'est pas responsable des retraitements. Le code est sous MIT. On ne publie ni les PDF BAM bruts, ni les tables par localité recopiées telles quelles, ni les microdonnées Findex.
