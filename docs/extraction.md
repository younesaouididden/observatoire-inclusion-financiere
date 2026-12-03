# Extraction, harmonisation et modèle de données (phases 1-2)

Dernière mise à jour : 2 décembre 2026. Les contrôles détaillés, régénérés à chaque exécution, sont dans [qualite_donnees.md](qualite_donnees.md).

## 1. Reproduire

```bash
pip install -r requirements.txt
python run_pipeline.py             # télécharge dans raw/, extrait, contrôle, construit le modèle
python run_pipeline.py --offline   # même chose sans retélécharger
python -m pytest
```

Résultat : `data/processed/model/*.parquet` et `data/observatoire.duckdb`. Le premier passage sur les PDF de comptes prend environ 2 minutes. Ensuite, un cache dans `data/interim/` (clé : SHA-256 du PDF et version du parseur) ramène l'exécution à une dizaine de secondes.

## 2. Méthode d'extraction des PDF BAM

**Outil : pdfplumber, lecture par position des mots.** Les tableaux BAM écrivent les milliers avec des espaces (« 1 035 179 533 »). Dans le tableau des comptes, deux colonnes voisines ne sont séparées que d'environ 2 points, soit le même écart qu'entre deux groupes de milliers. Découper le texte sur les espaces serait donc ambigu. Le parseur s'appuie plutôt sur ceci :

- les nombres sont alignés à droite sous leur en-tête, et le bord droit réel de chaque colonne est recalé page par page (valeur la plus fréquente des bords droits des nombres) ;
- un nombre est lu de droite à gauche à partir du mot qui touche le bord de colonne. On y rattache les groupes de 3 chiffres contigus, et seul le premier groupe d'un nombre peut avoir moins de 3 chiffres ;
- les lignes en gras (sous-total, total) sont décalées de 3 à 4 points, d'où une tolérance plus large pour le mot de fin de nombre.

Camelot n'a pas été retenu : il exige Ghostscript sous Windows et ne gère pas mieux ces séparateurs.

**Particularités traitées (et testées) :**

| Cas | Traitement |
| --- | --- |
| Ligne « Total » imprimée seule sur une page sans en-tête (comptes 2015, 2018-2020) | Le folio et les colonnes de la page précédente sont réutilisés |
| Chiffres qui se chevauchent dans la ligne Total du folio 6, décembre 2022 (le nombre déborde sur la colonne voisine) | Ligne marquée `unreadable`, jamais utilisée comme donnée ; le contrôle utilise sous-total + autres localités |
| Le code localité est répété sur les lignes d'agrégat (« 715 Total ») | Code effacé pour les agrégats |
| 2017 : le tableau des comptes liste toutes les localités, sans ligne « Autres localités » | Repéré, voir § 5 |

## 3. Valeurs lues sur des graphiques (profil national)

Les fiches « Statistiques sur les comptes bancaires » (2 pages par an) ne contiennent pas de tableau. Les chiffres sont soit dans le texte, soit dans des graphiques (images). Ils ont été saisis une fois dans `data/manual/bkam_profil_national.csv`. Chaque valeur a sa colonne `origin` :

- `pdf_text` : chiffre écrit dans le texte de la fiche ;
- `chart_label` : étiquette de donnée imprimée sur le graphique, lue sur un rendu de la page à 300-450 dpi.

Protocole et contrôles :

1. Seules les **étiquettes** des graphiques ont été saisies. Aucune valeur n'a été estimée à partir de la longueur d'une barre. Les graphiques par âge de 2020 à 2022 n'ont pas d'étiquettes et n'ont donc pas été saisis. Pour ces années, on garde seulement la tranche maximale citée dans le texte.
2. Contrôles automatiques (`check_profile`) : la valeur du graphique est égale à la valeur citée dans le texte de la même fiche (4 cas pour 2024-2025), la tranche citée est bien le maximum du graphique, le taux global est compris entre le taux des femmes et celui des hommes, et les totaux par catégorie sont cohérents avec les chiffres arrondis du texte.
3. Contrôle visuel : sur chaque graphique, l'ordre des longueurs de barres est cohérent avec les étiquettes saisies (vérifié pour 2023, 2024 et 2025).

## 3 bis. Microdonnées Findex 2025

- **Lecture :** `sources/findex.py` cherche le fichier dans tout `raw/findex/` (CSV en priorité, Stata ou SPSS acceptés) et le lit avec pandas, sans logiciel statistique.
- **Contrôles :** 1 014 répondants, Maroc seulement (`economycode`), les 22 variables utiles présentes, poids `wgt` positifs et de somme égale à l'effectif, variables de compte binaires, codes de sexe et de milieu égaux à 1 ou 2.
- **Codage à retenir :** `female` vaut 1 pour une femme et 2 pour un homme ; `urbanicity` vaut 1 ou 2 (libellés à confirmer dans le dictionnaire de la Banque mondiale avant toute ventilation urbain/rural) ; les questions `fin11a` à `fin11f` (raisons de ne pas avoir de compte) ne sont posées qu'aux personnes sans compte (464 valeurs manquantes) ; `educ` manque pour 4 répondants.
- **Premiers ordres de grandeur pondérés (contrôle, non publiés en l'état) :** 44,4 % des adultes ont un compte (42,5 % dans une institution financière, 5,9 % en mobile money), 34,7 % des femmes contre 54,6 % des hommes. Ces chiffres sont à rapprocher des valeurs publiées par la Banque mondiale en phase 3.
- **Diffusion :** le fichier brut et `data/processed/findex.parquet` sont ignorés par Git. Seuls des agrégats et des résultats de modèles seront publiés.

## 4. Harmonisation territoriale

Le découpage retenu est celui des 12 régions et 75 provinces ou préfectures, avec les codes géographiques du HCP (RGPH 2024). Code de région = code de province sans ses 3 derniers chiffres.

Correspondance localité BAM → province, par ordre de priorité (colonne `mapping_source`) :

1. `datagov_2025_code` : les 3 premiers chiffres du code guichet de data.gov.ma 2025 sont le code localité BAM. Vérifié : les 226 localités codées de décembre 2025 ont toutes une correspondance, avec exactement le même nombre de guichets conventionnels ;
2. `bam_code_name` : petite localité sans code dans le tableau des guichets, retrouvée par son nom dans un autre tableau BAM où elle a un code (le tableau des comptes 2017 liste toutes les localités) ;
3. `datagov_2025_name` : nom de localité dans data.gov.ma 2025 ;
4. `hcp_commune_name` : nom de commune HCP, accepté seulement si toutes les communes de ce nom sont dans la même province, et dans la région donnée par data.gov.ma 2022 quand elle existe ;
5. `manual_override` : 1 cas justifié dans `data/manual/locality_overrides.csv` (Meknassa, province de Taza).

Résultat : tous les guichets de 2017 à 2025 sont rattachés à une province. Il reste 1 guichet non rattaché en 2016 (Frouga). Les noms sont normalisés sans accents ni ponctuation (`norm_key`).

## 5. Ruptures et limites à signaler dans toute analyse

| Série | Problème | Conséquence |
| --- | --- | --- |
| Guichets/dépôts/crédits par localité | 2015 absent de la liste BAM | Trou dans la série 2014-2025 |
| Guichets/dépôts/crédits | Banques conventionnelles seulement (5 331 guichets en 2025, contre 5 550 dans data.gov.ma avec les banques participatives) | Préciser le périmètre |
| Guichets/dépôts/crédits | Localités de moins de 3 banques : nombre de guichets seulement, dépôts et crédits regroupés dans « Autres localités » (1 % des dépôts et 0,15 % des crédits en 2025) | Les dépôts et crédits provinciaux excluent cette part, qui est stockée à part (`fact_branches_other_aggregate`) |
| Guichets | -8 % en 2021 (6 356 → 5 840), avec des baisses dans 115 localités | Réduction réelle du réseau, pas un artefact d'extraction. À expliquer en phase 3 |
| Comptes de dépôt par localité | Hors 2017, les localités de moins de 3 banques sont regroupées (environ 2,3 % des comptes en 2024) | Les comptes des provinces rurales sont un peu sous-estimés ; 2017 montre des sauts artificiels (Tata +88 %, Assa-Zag +92 %) |
| Comptes de dépôt | Folio 5 « Autres comptes créditeurs » multiplié par 4,8 en 2022 (0,9 → 4,2 millions), surtout à Casablanca (+43 % de comptes) | Série principale = folios 1 à 4 (`deposit_accounts_core`), décision D1 dans [decisions.md](decisions.md) |
| Comptes de dépôt | Les folios 1 à 5 ne donnent pas exactement le folio 6 (écart maximal de 0,03 %, venant de BAM) | Toléré, et documenté dans les contrôles |
| Comptes de dépôt | Les comptes sont rattachés à la localité du guichet, pas au domicile du titulaire | Ce sont des comptes, pas des personnes |
| Profil national | 2024 : dénominateur RGPH 2024 (26,8 M d'adultes) au lieu de la projection HCP pour 2024 (28,2 M) ; le taux 2023 reposait sur la projection 2023 (27,8 M). Numérateur : titulaires d'au moins un compte **actif** (15,4 M en 2024), pas les titulaires de la page 1 (tous comptes) | Sur l'ancienne base, le taux 2024 serait de 54,6 % : environ 2,9 des 3,5 points de hausse 2023-2024 viennent du dénominateur (décision D5) |
| Profil national | Taux par âge : saut fort entre 2023 et 2024 (hommes 20-25 ans : 49 → 65 %) | Même rupture. Ne pas comparer les âges entre 2023 et 2024 |
| Profil national | 2025 : les deux tableaux de titulaires diffèrent de 9 817 personnes (0,05 %) | Écart venant de BAM |
| Indicateurs par habitant | Population légale RGPH 2024 utilisée pour toutes les années | Ratios des années anciennes légèrement sous-estimés (pas de population provinciale annuelle) |
| Indicateurs « par adulte » | Population de 15 ans et plus par province publiée seulement dans un tableau de bord, sans fichier téléchargeable | Ratios calculés par habitant (décision D2) |

## 6. Modèle de données

| Table | Grain | Publiable |
| --- | --- | --- |
| `dim_region`, `dim_province` | région, province (codes HCP, population totale, urbaine et rurale) | oui (HCP) |
| `dim_locality` | code localité BAM → province, région, méthode de correspondance | oui |
| `dim_time` | année, disponibilité de chaque source, note de rupture | oui |
| `fact_branches_locality` | année × localité : guichets, dépôts, crédits | **non** (table BAM par localité) |
| `fact_branches_other_aggregate` | année : dépôts et crédits des « autres localités » | non |
| `fact_accounts_locality` | année × localité × type de compte × résidence : nombre et encours | **non** |
| `fact_branches_datagov` | année × province × catégorie de banque : guichets (2022, 2025) | oui (ODbL) |
| `fact_profile_national` | année × indicateur × sexe × âge, avec l'origine de chaque valeur | oui, avec attribution |
| `ind_province_year`, `ind_region_year` | année × province ou région : volumes et ratios par habitant ; série principale des comptes : `deposit_accounts_core` | oui : ce sont les indicateurs à publier |

Le dossier `data/` produit par le pipeline n'est pas versionné. Seul `data/manual/` l'est (décision D3).
