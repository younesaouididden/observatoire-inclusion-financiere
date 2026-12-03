# Observatoire de l'inclusion financière au Maroc : résultats de la phase 3 (analyse)

2 décembre 2026, révisé le 2 décembre 2026 après revue (corrections E1 à E4, voir `docs/decisions.md`, D4 à D7). Ce document rassemble tous les résultats de l'analyse. Les chiffres viennent du notebook [`notebooks/03_analyse.ipynb`](../../notebooks/03_analyse.ipynb). Les tableaux complets sont dans [`tables/`](tables/) (CSV) et les graphiques dans [`figures/`](figures/).

**Question client.** Où l'accès aux services bancaires reste-t-il le plus faible au Maroc, et quels publics (femmes, jeunes, territoires) restent en retrait de la progression de la bancarisation ?

**Sommaire**
1. [Synthèse : sept constats](#1-synthèse--sept-constats)
2. [Test des hypothèses H1 à H4](#2-test-des-hypothèses-h1-à-h4)
3. [Volet territoire (offre)](#3-volet-territoire-offre)
4. [Volet profil national (genre, âge)](#4-volet-profil-national-genre-âge)
5. [Volet déterminants (Findex)](#5-volet-déterminants-findex)
6. [Limites](#6-limites)
7. [Sources et reproduction](#7-sources-et-reproduction)

---

## 1. Synthèse : sept constats

**1. Un Marocain sur cinq vit dans une province rurale qui a 2,4 fois moins de guichets par habitant que la moyenne.**
La typologie des provinces (k-means sur 73 provinces, 5 variables, 2024 ; comptes et encours des résidents seulement ; Aousserd et Moulay Yacoub rattachées ensuite) isole 22 provinces rurales sous-desservies (Al Haouz, Taounate, Azilal, El Kelâa Des-Sraghna, Zagora, Moulay Yacoub…). Elles regroupent 7,7 millions d'habitants, soit 21 % de la population, avec 0,62 guichet pour 10 000 habitants contre 1,49 au niveau national, et 284 comptes de dépôt de résidents pour 1 000 habitants contre 715 (hors Moulay Yacoub, sans comptes ventilés). Six provinces (2,2 millions d'habitants) sont sous 0,5 guichet pour 10 000 habitants. Entre régions, l'écart va de 0,87 (Drâa-Tafilalet) à 2,08 (Oriental). *Sources : [BAM-loc], [HCP]. Fig. 1 et 4.*

**2. Plus on passe du guichet au crédit, plus l'activité se concentre : Casablanca-Settat a 21 % de la population, 28 % des guichets, 38 % des dépôts et 66 % des crédits.**
Le Gini rapporté à la population, entre provinces, vaut 0,32 pour les guichets, 0,53 pour les dépôts et 0,76 pour les crédits. Le crédit enregistré par habitant va de 2 500 MAD (Drâa-Tafilalet) à 107 000 MAD (Casablanca-Settat). Limite importante : les crédits sont comptés au guichet qui les accorde, donc près des sièges et des grandes entreprises ; ces chiffres mesurent où le crédit est comptabilisé, pas l'accès des ménages au crédit. *Sources : [BAM-loc], [HCP]. Fig. 2.*

**3. Les guichets suivent la taille des provinces ; ce qui creuse l'écart, c'est l'urbanisation.**
Le nombre de guichets croît proportionnellement à la population (pente log-log 1,04, IC 95 % 0,88-1,21). Les dépôts (1,41) et les crédits (1,56) croissent plus vite que la population. L'inégalité d'accès physique est liée à l'urbanisation (corrélation de 0,58 entre guichets par habitant et part urbaine), plus qu'à la taille. *Sources : [BAM-loc], [HCP].*

**4. Depuis 2019, le réseau conventionnel a perdu un guichet sur six (-1 076, de 6 407 à 5 331), alors que les dépôts ont augmenté de 44 %.**
En volume, les fermetures se concentrent dans les métropoles et les pôles urbains (75 % des guichets fermés) ; les provinces rurales sous-desservies en perdent 57 (-11 %, contre -22 % pour Casablanca et Rabat). Entre régions, plus la densité de 2019 était forte, plus la baisse est forte (corrélation de rang de -0,62), avec une exception : Béni Mellal-Khénifra, parmi les moins équipées, perd 19 %, autant que l'Oriental. Plusieurs provinces rurales sont parmi les plus fortes baisses du pays (Sidi Kacem -29 %, Chefchaouen -25 %). Le parc des banques participatives compte 210 guichets en 2025 (190 en 2022, fenêtres comprises) : il ne compense pas les fermetures. La chute de 2021 (-516 guichets) est réelle, ce n'est pas une erreur d'extraction. *Sources : [BAM-loc], [data.gov]. Fig. 3.*

**5. L'écart de détention entre hommes et femmes reste d'environ 23 points depuis 2018 (73 % contre 50 % en 2025) ; le rattrapage se lit dans le ratio femmes/hommes, qui passe de 0,59 à 0,68.**
En points, l'écart vaut 23 en 2018, monte à 27 en 2020, puis redescend à 23 en 2025 : sa tendance dépend de l'année de départ (pente de -0,15 point par an depuis 2018, de -0,7 depuis le pic de 2020), et les taux sont publiés arrondis à l'entier. Le ratio femmes/hommes, insensible au changement de dénominateur de 2024, progresse nettement. Le rattrapage vient des nouveaux entrants : les femmes représentent 49 % des 936 000 primo-bancarisés de 2025, contre 39 % du stock de titulaires. L'écart s'ouvre à 20 ans et culmine entre 30 et 40 ans (33 points chez les 35-40 ans). Rupture : depuis 2024, BAM rapporte au RGPH 2024 ; sur l'ancienne base, le taux 2024 serait d'environ 54,6 % au lieu de 57,5 % recalculés (58 % publiés), donc l'essentiel de la hausse de 2024 vient du dénominateur. *Source : [BAM-cpt]. Fig. 5 et 6.*

**6. À âge, éducation, revenu, activité et milieu égaux, être une femme reste associé à une probabilité d'avoir un compte inférieure de 15 points.**
Logit pondéré sur le Findex : effet marginal moyen de -14,8 points (IC bootstrap -22,1 à -8,3 ; odds ratio 0,50, p < 0,001), soit environ les trois quarts de l'écart brut de 19,9 points. Le résultat tient sans pondération (-13,8) et quand on ajoute Internet, téléphone et pièce d'identité (-15,6). Le quart restant de l'écart brut n'est attribué à aucune variable : aucune décomposition (Fairlie ou Oaxaca-Blinder) n'a été faite, et dans un logit la différence entre écart brut et effet marginal ne se répartit pas entre les variables. On sait seulement que 79 % des femmes sont hors population active, contre 46 % des hommes, et qu'être hors population active est associé à -10 points. Les femmes hors population active (40 % des adultes, taux de détention de 30 %) forment la moitié des adultes sans compte ; l'écart de genre à caractéristiques égales n'y est pas significativement plus fort que chez les actifs (section 5.4). C'est une association, pas un effet causal du genre. *Source : [Findex]. Fig. 7.*

**7. Au niveau individuel, le premier facteur observé est l'éducation ; le revenu n'a pas d'effet significatif et l'effet du milieu rural n'est pas détectable.**
Avoir fait des études supérieures plutôt que primaires est associé à +47 points de probabilité d'avoir un compte (+15 pour le secondaire). Aucun quintile de revenu ne se distingue significativement du premier (tous les intervalles contiennent 0). Une fois ces caractéristiques prises en compte, l'effet propre du milieu rural est de -1 point, avec un intervalle de -9 à +6 : c'est une absence de preuve, pas une preuve d'absence, et un effet de plusieurs points reste compatible avec les données. Parmi les adultes sans compte, 76 % citent le manque d'argent et 18 % la distance (21 % des femmes). Ce constat individuel ne contredit pas le constat 1, qui porte sur des provinces ; le projet n'a pas de données d'éducation par province et l'échantillon Findex (1 014 personnes, sans région) ne permet pas de relier les deux. *Source : [Findex].*

---

## 2. Test des hypothèses H1 à H4

| Hypothèse | Verdict | Preuve principale |
| --- | --- | --- |
| H1 : l'accès physique est très inégal et ne suit pas la population | **Partiellement validée** | Très inégal : de 0,87 à 2,08 guichets pour 10 000 hab. entre régions, de 0,14 à 5,28 entre provinces (CV pondéré 0,63). Mais en moyenne les guichets suivent la population (pente 1,04, IC 0,88-1,21 ; Gini 0,32) : l'inégalité suit l'urbanisation. |
| H2 : les dépôts et surtout les crédits sont plus concentrés que les guichets | **Validée** | Gini provincial 0,32 (guichets), 0,53 (dépôts), 0,76 (crédits). Casablanca-Settat : 28 % des guichets, 38 % des dépôts, 66 % des crédits. |
| H3 : l'écart H/F se réduit mais reste supérieur à 20 points | **Partiellement validée** | Supérieur à 20 points : confirmé (23 en 2025 ; Findex 19,9 en 2024, IC 12,8-26,9). Réduction : pas en points (23 en 2018 comme en 2025, pic de 27 en 2020), mais en ratio femmes/hommes (0,59 en 2018, 0,68 en 2025). |
| H4 : à caractéristiques égales, le genre reste significatif | **Validée** | Effet marginal de -14,8 points (IC -22,1 à -8,3), stable dans les trois spécifications. |

---

## 3. Volet territoire (offre)

Périmètre : banques conventionnelles, décembre de chaque année. Guichets, dépôts et crédits de 2016 à 2025 (2015 absent). Comptes de dépôt de 2014 à 2024 (série `deposit_accounts_core` : chèques, courants, épargne, terme). Dénominateur : population légale RGPH 2024, tous âges, pour toutes les années.

### 3.1 Photographie régionale (2025 ; comptes 2024)

![Guichets par région](figures/fig1_guichets_par_region.png)

| Région | Population (M) | Part urbaine (%) | Guichets | Guichets / 10 000 hab. | Comptes résidents / 1 000 hab. (2024) | Comptes tous déposants / 1 000 hab. (2024) | Encours résidents / hab. (MAD, 2024) | Dépôts tous déposants / hab. (MAD) | Crédits / hab. (MAD) | Crédits / dépôts | Part non résidente des comptes (%) | Part non résidente des encours (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| l'Oriental | 2,29 | 66 | 478 | 2,08 | 834 | 1 042 | 22 694 | 46 333 | 8 957 | 0,19 | 20,0 | 47,6 |
| Casablanca-Settat | 7,69 | 73 | 1 487 | 1,93 | 970 | 1 037 | 54 955 | 67 755 | 107 482 | 1,59 | 6,4 | 9,5 |
| Laâyoune-Sakia El Hamra | 0,45 | 92 | 70 | 1,55 | 798 | 804 | 19 959 | 23 884 | 22 172 | 0,93 | 0,8 | 1,0 |
| Rabat-Salé-Kénitra | 5,13 | 71 | 786 | 1,53 | 797 | 850 | 34 518 | 45 257 | 38 483 | 0,85 | 6,2 | 11,4 |
| Fès-Meknès | 4,47 | 64 | 625 | 1,40 | 694 | 757 | 16 505 | 23 686 | 10 102 | 0,43 | 8,3 | 23,8 |
| Dakhla-Oued Ed-Dahab | 0,22 | 80 | 30 | 1,36 | 627 | 629 | 16 228 | 20 647 | 9 435 | 0,46 | 0,4 | 0,6 |
| Souss-Massa | 3,02 | 60 | 401 | 1,33 | 655 | 705 | 19 275 | 25 915 | 14 144 | 0,55 | 7,1 | 17,9 |
| Tanger-Tétouan-Al Hoceima | 4,03 | 65 | 506 | 1,26 | 612 | 697 | 20 235 | 29 946 | 9 797 | 0,33 | 12,1 | 26,5 |
| Guelmim-Oued Noun | 0,45 | 67 | 56 | 1,25 | 621 | 666 | 10 209 | 14 929 | 3 884 | 0,26 | 6,8 | 24,8 |
| Béni Mellal-Khénifra | 2,53 | 51 | 274 | 1,08 | 537 | 616 | 12 013 | 20 284 | 4 362 | 0,22 | 12,8 | 37,2 |
| Marrakech-Safi | 4,89 | 46 | 474 | 0,97 | 496 | 529 | 15 647 | 20 692 | 8 832 | 0,43 | 6,2 | 15,7 |
| Drâa-Tafilalet | 1,66 | 37 | 144 | 0,87 | 456 | 491 | 7 806 | 11 363 | 2 543 | 0,22 | 7,1 | 21,3 |
| **Maroc** | 36,83 | 63 | 5 331 | 1,45 | 715 | 782 | 27 215 | 36 864 | 33 781 | 0,92 | | |

Comptes et encours par habitant : résidents seulement (décision D4), puisque le dénominateur est la population résidente. Les colonnes « tous déposants » sont données pour comparaison avec la version précédente.

**L'Oriental, un cas à part.** Il a la plus forte densité de guichets du pays. Une fois les non-résidents exclus, il n'est plus premier pour les comptes par habitant (834 pour 1 000 habitants, derrière Casablanca-Settat, 970), et l'encours des comptes de ses résidents (22 700 MAD par habitant) est inférieur à la moyenne nationale (27 200). Les non-résidents, presque tous des MRE, détiennent 20 % des comptes de la région et 48 % de leurs encours. Avec un ratio crédits/dépôts de 0,19, le réseau de l'Oriental collecte beaucoup d'épargne des MRE et enregistre peu de crédits. Comme les crédits sont comptés au guichet qui les accorde, ce ratio ne dit pas à lui seul combien l'économie locale est financée. C'est une lecture d'agrégats, qui ne dit rien d'un client en particulier.

### 3.2 Concentration

![Courbes de Lorenz par province](figures/fig2_lorenz_provinces.png)

Le Gini rapporté à la population vaut 0 quand chaque territoire a la même quantité par habitant. Le HHI (0 à 10 000) et la part des 3 premiers se comparent à ceux de la population elle-même.

**12 régions (2025)**

| Ressource | Gini vs population | HHI | Part des 3 premiers (%) | Part du premier (%) | CV du ratio / hab. |
| --- | ---: | ---: | ---: | ---: | ---: |
| Population | – | 1 250 | 48,1 | 20,9 | – |
| Guichets | 0,14 | 1 476 | 54,4 | 27,9 | 0,25 |
| Comptes de dépôt des résidents (2024) | 0,13 | 1 503 | 55,7 | 28,3 | 0,24 |
| Dépôts | 0,27 | 2 072 | 64,4 | 38,4 | 0,50 |
| Encours des comptes des résidents (2024) | 0,31 | 2 341 | 68,0 | 42,2 | 0,58 |
| Crédits | 0,56 | 4 716 | 85,9 | 66,4 | 1,16 |

**75 provinces et préfectures (2025 ; 73 pour les dépôts et crédits)**

| Ressource | Gini vs population | HHI | Part des 3 premiers (%) | Part du premier (%) | CV du ratio / hab. |
| --- | ---: | ---: | ---: | ---: | ---: |
| Population | – | 246 | 17,1 | 8,7 | – |
| Guichets | 0,32 | 574 | 29,9 | 19,7 | 0,63 |
| Comptes de dépôt des résidents (2024) | 0,31 | 592 | 30,3 | 20,1 | 0,61 |
| Dépôts | 0,53 | 1 321 | 49,0 | 32,9 | 1,25 |
| Encours des comptes des résidents (2024) | 0,55 | 1 573 | 53,2 | 36,5 | 1,36 |
| Crédits | 0,76 | 4 235 | 78,8 | 63,6 | 2,20 |

Aousserd et Moulay Yacoub n'ont que des localités de moins de 3 banques. Leurs dépôts et crédits sont dans l'agrégat « Autres localités » de BAM (1 % des dépôts, 0,15 % des crédits), qui n'est pas ventilé.

### 3.3 Les ressources suivent-elles la population ?

Régression entre provinces : log(ressource) = a + b × log(population), erreurs-types robustes. Une pente b = 1 signifie que la ressource est proportionnelle à la population ; b > 1, qu'elle se concentre dans les provinces les plus peuplées.

| Ressource | Pente | IC 95 % bas | IC 95 % haut | R² | n |
| --- | ---: | ---: | ---: | ---: | ---: |
| Guichets | 1,04 | 0,88 | 1,21 | 0,73 | 75 |
| Comptes de dépôt des résidents (2024) | 1,12 | 0,96 | 1,28 | 0,75 | 73 |
| Dépôts | 1,41 | 1,20 | 1,61 | 0,69 | 73 |
| Crédits | 1,56 | 1,21 | 1,91 | 0,64 | 73 |

Guichets pour 10 000 habitants par province : minimum 0,14, médiane 1,09, maximum 5,28. Corrélation avec la part de population urbaine : 0,58. Les six provinces sous 0,5 guichet pour 10 000 habitants (2,2 millions d'habitants) sont Moulay Yacoub, Al Haouz, Chefchaouen, Zagora, Chichaoua et Youssoufia.

### 3.4 Évolution 2016-2025

![Tendance du réseau](figures/fig3_tendance_reseau.png)

| Année | Guichets | Guichets / 10 000 hab. | Dépôts (Mds MAD) | Crédits (Mds MAD) | Comptes / 1 000 hab. |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2014 | – | – | – | – | 517 |
| 2015 | – | – | – | – | 551 |
| 2016 | 6 283 | 1,71 | 856 | 813 | 593 |
| 2017 | 6 344 | 1,72 | 905 | 840 | 672 |
| 2018 | 6 403 | 1,74 | 929 | 894 | 690 |
| 2019 | 6 407 | 1,74 | 955 | 935 | 724 |
| 2020 | 6 356 | 1,73 | 1 004 | 973 | 757 |
| 2021 | 5 840 | 1,59 | 1 058 | 1 000 | 723 |
| 2022 | 5 716 | 1,55 | 1 130 | 1 065 | 738 |
| 2023 | 5 606 | 1,52 | 1 168 | 1 117 | 787 |
| 2024 | 5 485 | 1,49 | 1 275 | 1 167 | 782 |
| 2025 | 5 331 | 1,45 | 1 371 | 1 246 | – |

La population est fixée au RGPH 2024 pour toutes les années : la baisse des guichets par habitant est donc sous-estimée pour les années anciennes. Les montants sont en dirhams courants (non corrigés de l'inflation). Le saut des comptes en 2017 vient du changement de tableau BAM (toutes les localités listées cette année-là).

**Variation du nombre de guichets par région, 2019-2025**

| Région | Guichets 2019 | Guichets 2025 | Évolution (%) |
| --- | ---: | ---: | ---: |
| Casablanca-Settat | 1 875 | 1 487 | -20,7 |
| Béni Mellal-Khénifra | 339 | 274 | -19,2 |
| l'Oriental | 588 | 478 | -18,7 |
| Tanger-Tétouan-Al Hoceima | 606 | 506 | -16,5 |
| Rabat-Salé-Kénitra | 936 | 786 | -16,0 |
| Souss-Massa | 470 | 401 | -14,7 |
| Marrakech-Safi | 554 | 474 | -14,4 |
| Fès-Meknès | 719 | 625 | -13,1 |
| Laâyoune-Sakia El Hamra | 79 | 70 | -11,4 |
| Guelmim-Oued Noun | 60 | 56 | -6,7 |
| Drâa-Tafilalet | 154 | 144 | -6,5 |
| Dakhla-Oued Ed-Dahab | 27 | 30 | +11,1 |

Guichets par catégorie de banque (data.gov.ma, ODbL) : en 2022, 5 715 conventionnels, 145 participatifs et 45 fenêtres participatives ; en 2025, 5 331 conventionnels et 210 participatifs.

**Variation des guichets par groupe de la typologie, 2019-2025**

| Groupe | Guichets 2019 | Guichets 2025 | Évolution | Évolution (%) | Part des fermetures (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1. Métropoles financières | 1 693 | 1 322 | -371 | -21,9 | 34,5 |
| 2. Pôles urbains bien desservis | 2 734 | 2 299 | -435 | -15,9 | 40,4 |
| 3. Provinces intermédiaires | 1 459 | 1 246 | -213 | -14,6 | 19,8 |
| 4. Provinces rurales sous-desservies | 521 | 464 | -57 | -10,9 | 5,3 |

Plus fortes baisses provinciales (provinces d'au moins 20 guichets en 2019) : Sidi Kacem -29 % (groupe 4), Chefchaouen -25 % (groupe 4), Sidi Slimane et Figuig -25 % (groupe 3), Casablanca -24 %, Al Hoceima -24 %, Béni Mellal et Nador -22 %. Corrélation de rang entre la densité régionale de 2019 et la variation 2019-2025 : -0,62 (12 régions).

### 3.5 Les villes (2025)

Rapprochement exact entre la localité BAM et la commune HCP de même nom, dans la même province, pour les localités de 30 guichets ou plus. Les contours peuvent différer : ce sont des ordres de grandeur. Le ratio est arrondi au dixième et publié sans la population de la commune : avec les deux, on retrouverait le nombre exact de guichets de la localité, que BAM publie dans des tables qui ne sont pas redistribuées ici. Ratio médian des 24 villes : 2,6 guichets pour 10 000 habitants (Maroc : 1,45).

| Ville | Guichets / 10 000 hab. |
| --- | ---: |
| Rabat | 5,3 |
| Nador | 4,8 |
| Berkane | 4,6 |
| Tiznit | 3,7 |
| Agadir | 3,4 |
| Casablanca | 3,3 |
| El Jadida | 3,2 |
| Oujda | 3,0 |
| Meknès | 2,9 |
| Témara | 2,8 |
| Taza | 2,8 |
| Marrakech | 2,7 |
| Khouribga | 2,5 |
| Béni Mellal | 2,4 |
| Kénitra | 2,3 |
| Berrechid | 2,2 |
| Settat | 2,1 |
| Laâyoune | 2,0 |
| Fès | 2,0 |
| Tanger | 1,8 |
| Tétouan | 1,7 |
| Safi | 1,7 |
| Aït Melloul | 1,6 |
| Salé | 1,4 |

Les grandes villes de l'Oriental (Nador, Berkane, Oujda) sont parmi les mieux équipées, ce qui va dans le sens d'un réseau tourné vers les MRE. Salé, Tanger et Fès ont une densité proche de la moyenne nationale malgré leur taille.

### 3.6 Typologie des provinces

- **Unité :** les 73 provinces dont les dépôts et crédits sont ventilés, en 2024 (dernière année où les comptes existent, pour que toutes les variables soient de la même année). Aousserd et Moulay Yacoub n'ont que des localités de moins de 3 banques (dépôts, crédits et comptes dans l'agrégat « Autres localités ») : elles sont rattachées ensuite comme unités supplémentaires, au groupe dont le centre est le plus proche sur les deux variables qu'elles ont (guichets par habitant et part urbaine, standardisées comme pour les 73), sans déplacer les centres.
- **Variables standardisées :** guichets pour 10 000 hab., log de l'encours des comptes des résidents par habitant, log des crédits par habitant, comptes de dépôt des résidents pour 1 000 hab., part de population urbaine. Comptes et encours : résidents seulement (décision D4) ; les crédits ne sont pas ventilés par résidence.
- **Méthode :** k-means (50 initialisations). Stabilité mesurée par bootstrap : k-means refait sur 200 rééchantillonnages des provinces, accord avec la partition complète (indice de Rand ajusté, médiane et premier quartile). L'accord avec la classification de Ward est donné pour information.

| k | Silhouette | Inertie | Plus petit groupe | Accord k-means/Ward (ARI) | Stabilité bootstrap, ARI médian | ARI, 1er quartile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0,45 | 191 | 24 | 0,19 | 0,76 | 0,22 |
| 3 | 0,42 | 114 | 2 | 0,80 | 0,62 | 0,43 |
| **4** | 0,36 | 77 | 2 | 0,58 | **0,76** | **0,63** |
| 5 | 0,33 | 64 | 2 | 0,42 | 0,65 | 0,44 |
| 6 | 0,31 | 54 | 2 | 0,46 | 0,53 | 0,46 |
| 7 | 0,31 | 46 | 2 | 0,65 | 0,64 | 0,56 |

**Choix de k = 4.** k = 4 est la partition la plus régulièrement stable au bootstrap (ARI médian 0,76, premier quartile 0,63). k = 2 a le même ARI médian (0,76) mais très dispersé (premier quartile 0,22) : la coupure en deux groupes change d'un échantillon à l'autre. L'inertie baisse de 191 (k = 2) à 114, 77, puis 64 (k = 5). L'accord k-means/Ward est meilleur à k = 3 (0,80) qu'à k = 4 (0,58) ; il compare deux méthodes et ne mesure pas la stabilité (la version précédente le citait à tort comme preuve de stabilité). Le groupe 1 ne compte que deux préfectures (Casablanca, Rabat) : ce sont des points extrêmes, isolés par toutes les méthodes. Les quatre groupes sont des niveaux successifs d'un même gradient bancarisation-urbanisation plus que des profils de nature différente.

**Effet de l'exclusion des non-résidents.** Par rapport à la typologie calculée sur tous les déposants, 4 provinces sur 73 changent de groupe : Béni Mellal et Tarfaya passent des provinces intermédiaires aux pôles urbains ; Midelt et Taroudannt passent des provinces rurales sous-desservies aux provinces intermédiaires. Les provinces du Rif et de l'Oriental, où la part des non-résidents est la plus forte (Driouch 35 %, Al Hoceima et Nador 24 %, Berkane 22 %, Taourirt 20 % des comptes), ne changent pas de groupe.

![Typologie des provinces](figures/fig4_typologie_provinces.png)

| Type | Provinces | Part de la population (%) | Guichets / 10 000 hab. | Comptes résidents / 1 000 hab. | Encours résidents / hab. (MAD) | Crédits / hab. (MAD) | Part urbaine (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. Métropoles financières | 2 | 10 | 3,66 | 1 778 | 128 255 | 232 418 | 100 |
| 2. Pôles urbains bien desservis | 22 | 37 | 1,76 | 844 | 25 871 | 15 682 | 84 |
| 3. Provinces intermédiaires | 29 | 33 | 1,07 | 523 | 11 640 | 6 103 | 51 |
| 4. Provinces rurales sous-desservies | 22 | 21 | 0,62 | 284 | 5 009 | 1 889 | 27 |

Moyennes pondérées par la population, parts calculées sur les 75 provinces. Unités supplémentaires : Moulay Yacoub (0,14 guichet pour 10 000 habitants, minimum national, part urbaine 25 %) rejoint le groupe 4 ; Aousserd (2,04 guichets, part urbaine 46 %, 24 500 habitants) rejoint le groupe 3. Elles comptent dans les guichets, la part urbaine et la population du groupe, pas dans les comptes, encours et crédits (non ventilés).

- **1. Métropoles financières :** Casablanca, Rabat.
- **2. Pôles urbains bien desservis :** Agadir-Ida-Ou-Tanane, Berkane, Béni Mellal, Fès, Guelmim, Inezgane-Aït Melloul, Khouribga, Laâyoune, M'diq-Fnideq, Marrakech, Meknès, Mohammadia, Nador, Oued Ed-Dahab, Oujda-Angad, Salé, Skhirate-Témara, Tan-Tan, Tanger-Assilah, Tarfaya, Tiznit, Tétouan.
- **3. Provinces intermédiaires :** Al Hoceima, Aousserd (supplémentaire), Benslimane, Berrechid, Boujdour, Driouch, El Hajeb, El Jadida, Errachidia, Es-Semara, Figuig, Fquih Ben Salah, Guercif, Ifrane, Jerada, Khémisset, Khénifra, Kénitra, Larache, Midelt, Nouaceur, Ouarzazate, Safi, Sefrou, Settat, Sidi Slimane, Taourirt, Taroudannt, Taza.
- **4. Provinces rurales sous-desservies :** Al Haouz, Assa-Zag, Azilal, Boulemane, Chefchaouen, Chichaoua, Chtouka-Aït Baha, El Kelâa Des-Sraghna, Essaouira, Fahs-Anjra, Médiouna, Moulay Yacoub (supplémentaire), Ouezzane, Rehamna, Sidi Bennour, Sidi Ifni, Sidi Kacem, Taounate, Tata, Tinghir, Youssoufia, Zagora.

**Provinces périurbaines.** Médiouna et Moulay Yacoub (groupe 4), comme Nouaceur (groupe 3), paraissent mal desservies parce que leurs habitants utilisent les guichets de la ville voisine (Casablanca, Fès), comptés dans la préfecture de la ville. C'est une limite du découpage administratif, pas un désert bancaire. Sans Médiouna et Moulay Yacoub, le groupe 4 compte 20 provinces, 7,2 millions d'habitants (19 % de la population), 0,63 guichet pour 10 000 habitants et 284 comptes de résidents pour 1 000 habitants : ses ratios ne changent presque pas.

**Aousserd.** Rattachée aux provinces intermédiaires d'après sa part urbaine (46 %), alors que sa densité de guichets (2,04 pour 10 000 habitants, 24 500 habitants) dépasse celle des pôles urbains : c'est un très petit dénominateur, à lire avec prudence.

La répartition de la population de chaque région entre les quatre types est dans le notebook (section 1.7).

---

## 4. Volet profil national (genre, âge)

Source : fiches annuelles BAM « Statistiques sur les comptes bancaires ». Taux de détention = personnes physiques résidentes titulaires d'au moins un compte **actif**, rapportées à la population adulte résidente (15 ans et plus) ; c'est la définition des fiches BAM 2022-2025 (p. 2). Le numérateur n'est pas le nombre de titulaires de la page 1 des fiches (tous comptes, actifs ou non : 16,5 millions en 2024). **Rupture 2024 :** BAM utilise le RGPH 2024 (26,8 millions d'adultes) au lieu de la projection HCP pour 2024 (28,2 millions) ; le taux 2023 reposait sur la projection 2023 (27,8 millions).

**Contrôle du taux publié et mesure de la rupture**

| Année | Titulaires d'un compte actif (M) | Population adulte (M) | Taux recalculé (%) | Taux publié (%) |
| --- | ---: | ---: | ---: | ---: |
| 2020 | 14,14 | 26,6 (projection) | 53,2 | 53 |
| 2022 | 14,5 | 27,4 (projection) | 52,9 | 53 |
| 2023 | 15,0 | 27,8 (projection) | 54,0 | 54 |
| 2024 | 15,4 | 26,8 (RGPH 2024) | 57,5 | 58 |
| 2024, ancienne base | 15,4 | 28,2 (projection) | 54,6 | – |

Chaque taux publié se retrouve à moins d'un point près à partir de ses deux entrées, elles-mêmes arrondies à 0,1 million dans le texte de BAM (contrôle ajouté au pipeline). Entre 2023 et 2024, le taux recalculé gagne 3,5 points ; sur l'ancienne base, il n'en gagnerait que 0,7. Environ 2,9 des 3,5 points viennent donc du changement de dénominateur. BAM l'écrit elle-même : l'évolution « s'explique principalement » par la prise en compte du RGPH (fiche 2024, p. 2). En 2025, sur la même base qu'en 2024, le taux passe à 62 % avec une hausse de 7 % des titulaires actifs (16,5 millions).

### 4.1 Taux de détention par sexe, 2018-2025

![Détention par genre](figures/fig5_detention_genre.png)

| Année | Ensemble (%) | Hommes (%) | Femmes (%) | Écart (pts) | Ratio F/H | Rupture RGPH |
| --- | ---: | ---: | ---: | ---: | ---: | :---: |
| 2018 | 47 | 56 | 33 | 23 | 0,59 | |
| 2019 | 52 | 62 | 37 | 25 | 0,60 | |
| 2020 | 53 | 67 | 40 | 27 | 0,60 | |
| 2021 | 53 | 66 | 40 | 26 | 0,61 | |
| 2022 | 53 | 65 | 41 | 24 | 0,63 | |
| 2023 | 54 | 67 | 42 | 25 | 0,63 | |
| 2024 | 58 | 70 | 46 | 24 | 0,66 | oui |
| 2025 | 62 | 73 | 50 | 23 | 0,68 | oui |

**Lecture de l'écart de genre.** En points, l'écart ne baisse pas sur la période : 23 points en 2018 comme en 2025, avec un pic de 27 en 2020. Une pente estimée depuis 2018 vaut -0,15 point par an ; depuis 2020, -0,7 point par an. Les taux étant publiés arrondis à l'entier, chaque écart est connu à environ un point près. Le changement de dénominateur de 2024 gonfle aussi l'écart en points (les deux taux sont multipliés par environ 28,2 / 26,8), mais pas le ratio femmes/hommes. Ce ratio progresse de 0,59 (2018) à 0,63 (2023), puis 0,68 (2025) : c'est la bonne mesure du rattrapage. Aucune extrapolation de date n'est retenue.

### 4.2 Titulaires, primo-bancarisés, multibancarisation

| Année | Titulaires marocains résidents, tous comptes (M) | Part des femmes (%) | Primo-bancarisés (milliers) | dont femmes (%) | Multibancarisés (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2019 | – | – | 760 | – | – |
| 2020 | 14,59 | 37,0 | 543 | 44 | 47,1 |
| 2021 | 14,95 | 37,4 | 579 | 45 | 50,6 |
| 2022 | 14,69 | 38,0 | 645 | 43 | 50,7 |
| 2023 | 15,48 | 38,0 | 875 | 45 | 51,7 |
| 2024 | 16,50 | 39,0 | 884 | 45 | 53,0 |
| 2025 | 17,13 | 39,0 | 936 | 49 | 54,0 |

Multibancarisés = titulaires d'au moins deux comptes, en part de l'ensemble des titulaires. Chaque année, les femmes sont plus présentes parmi les nouveaux titulaires (43 à 49 %) que dans le stock (37 à 39 %) : l'écart se comble par les entrées.

### 4.3 Par âge (2025)

![Détention par âge et genre](figures/fig6_detention_age_genre.png)

| Âge | Hommes (%) | Femmes (%) | Écart (pts) |
| --- | ---: | ---: | ---: |
| 15-20 | 14 | 12 | 2 |
| 20-25 | 70 | 49 | 21 |
| 25-30 | 85 | 56 | 29 |
| 30-35 | 82 | 51 | 31 |
| 35-40 | 83 | 50 | 33 |
| 40-45 | 79 | 49 | 30 |
| 45-50 | 79 | 53 | 26 |
| 50-55 | 75 | 53 | 22 |
| 55-60 | 77 | 57 | 20 |
| 60+ | 84 | 62 | 22 |

Les taux par âge ne sont lisibles que pour 2023-2025 (graphiques étiquetés). On ne compare pas 2023 et 2024 à cause de la rupture.

---

## 5. Volet déterminants (Findex)

**Données.** Global Findex 2025, Maroc : 1 014 adultes interrogés en 2024, poids d'enquête `wgt`. Les taux pondérés recalculés ici (44,4 % ; femmes 34,7 % ; hommes 54,6 %) sont identiques aux valeurs publiées par la Banque mondiale (indicateurs WDI FX.OWN.TOTL.ZS, .FE.ZS et .MA.ZS pour 2024 : 44,39 / 34,68 / 54,63). Le Findex (déclaratif, banque ou mobile money) donne un niveau plus bas que BAM (58 % en 2024, titulaires recensés). Les deux sources ne mesurent pas la même chose : on n'utilise le Findex que pour les écarts entre groupes.

**Méthode.** Logit pondéré (poids normalisés en variance), erreurs-types robustes HC1. Effets marginaux moyens (AME) en points de pourcentage, avec intervalles par bootstrap (500 tirages). Le fichier public n'a ni strates ni grappes : les erreurs-types ignorent l'effet de plan et sont sans doute trop optimistes.

### 5.1 Taux pondérés par groupe

| Groupe | Détient un compte (%) | n |
| --- | ---: | ---: |
| Ensemble | 44,4 | 1 014 |
| Hommes | 54,6 | 454 |
| Femmes | 34,7 | 560 |
| Urbain | 48,1 | 559 |
| Rural | 39,9 | 455 |
| 15-24 ans | 30,2 | 185 |
| 25-34 ans | 46,5 | 194 |
| 35-49 ans | 49,4 | 281 |
| 50 ans et plus | 50,7 | 354 |
| Primaire ou moins | 38,9 | 634 |
| Secondaire | 47,6 | 297 |
| Supérieur | 84,0 | 79 |
| Revenu Q1 (20 % les plus pauvres) | 38,2 | 192 |
| Revenu Q2 | 44,3 | 183 |
| Revenu Q3 | 44,7 | 195 |
| Revenu Q4 | 36,0 | 180 |
| Revenu Q5 (20 % les plus riches) | 58,8 | 264 |
| Dans la population active | 56,4 | 371 |
| Hors population active | 37,2 | 643 |

Écart brut hommes/femmes : 19,9 points (IC bootstrap 12,8-26,9). Part hors population active : 79 % des femmes, 46 % des hommes.

### 5.2 Modèle principal : effets marginaux moyens

![Effets marginaux](figures/fig7_effets_marginaux.png)

n = 1 010 (4 réponses sans niveau d'éducation exclues). Pseudo-R² de McFadden 0,13 ; AUC pondérée 0,73.

| Variable | AME (pts) | IC 95 % bas | IC 95 % haut | Odds ratio | p |
| --- | ---: | ---: | ---: | ---: | ---: |
| Femme (vs homme) | -14,8 | -22,1 | -8,3 | 0,50 | < 0,001 |
| Rural (vs urbain) | -1,2 | -9,1 | 5,8 | 0,94 | 0,72 |
| Hors population active | -10,4 | -18,1 | -3,5 | 0,61 | 0,006 |
| Âge 15-24 (vs 25-34) | -16,6 | -26,5 | -7,2 | 0,42 | < 0,001 |
| Âge 35-49 (vs 25-34) | 9,3 | -0,8 | 19,5 | 1,55 | 0,07 |
| Âge 50+ (vs 25-34) | 11,9 | 2,0 | 22,5 | 1,75 | 0,02 |
| Éducation secondaire (vs primaire ou moins) | 15,3 | 7,2 | 23,6 | 2,04 | < 0,001 |
| Éducation supérieure (vs primaire ou moins) | 46,5 | 33,6 | 57,0 | 11,55 | < 0,001 |
| Revenu Q2 (vs Q1) | 3,3 | -7,5 | 13,5 | 1,17 | 0,54 |
| Revenu Q3 (vs Q1) | 0,5 | -9,6 | 10,6 | 1,02 | 0,93 |
| Revenu Q4 (vs Q1) | -6,2 | -16,6 | 3,3 | 0,74 | 0,24 |
| Revenu Q5 (vs Q1) | 9,2 | -0,5 | 20,1 | 1,54 | 0,08 |

L'effet propre du genre (-14,8 points) représente environ 74 % de l'écart brut (19,9 points).

### 5.3 Robustesse

Le modèle 2 ajoute l'usage d'Internet, le téléphone mobile et la pièce d'identité. Ces variables sont en partie des conséquences ou des compagnons de la bancarisation : elles servent à vérifier que l'effet du genre ne disparaît pas, pas à être lues comme causales. Modèle 2 : pseudo-R² 0,15, AUC 0,75.

| Variable (AME, pts) | M1 pondéré | M1 non pondéré | M2 (+ canaux) |
| --- | ---: | ---: | ---: |
| Femme (vs homme) | -14,8 | -13,8 | -15,6 |
| Rural (vs urbain) | -1,2 | -3,1 | 0,3 |
| Hors population active | -10,4 | -10,3 | -8,3 |
| Âge 15-24 (vs 25-34) | -16,6 | -18,5 | -12,2 |
| Âge 35-49 (vs 25-34) | 9,3 | 7,1 | 11,0 |
| Âge 50+ (vs 25-34) | 11,9 | 8,4 | 16,0 |
| Éducation secondaire | 15,3 | 16,8 | 12,1 |
| Éducation supérieure | 46,5 | 41,4 | 40,8 |
| Revenu Q2 (vs Q1) | 3,3 | 7,6 | 4,6 |
| Revenu Q3 (vs Q1) | 0,5 | 2,1 | 0,5 |
| Revenu Q4 (vs Q1) | -6,2 | -2,3 | -7,3 |
| Revenu Q5 (vs Q1) | 9,2 | 12,1 | 7,6 |
| Utilise Internet | – | – | 13,2 |
| A un téléphone mobile | – | – | 8,4 |
| A une pièce d'identité | – | – | 29,6 |

### 5.4 Les femmes hors de la population active (groupe cible de la recommandation 2)

Taux pondérés, IC bootstrap à 95 % (500 tirages). *Tables : `findex_women_out_of_workforce.csv`, `logit_gender_by_activity.csv`.*

| Groupe | n | Taux de détention (%) | Part des adultes (%) | Part des adultes sans compte (%) |
| --- | ---: | ---: | ---: | ---: |
| Hommes actifs | 251 | 58,8 (51,0-65,8) | 26,5 | 19,6 (15,7-23,6) |
| Hommes hors population active | 203 | 49,6 (42,2-56,8) | 22,1 | 20,1 (16,2-23,9) |
| Femmes actives | 120 | 50,3 (40,8-60,6) | 10,9 | 9,8 (6,9-12,5) |
| Femmes hors population active | 440 | 30,5 (25,6-35,4) | 40,4 | 50,6 (46,0-55,3) |

Avec une interaction femme × hors population active dans le modèle principal, l'effet marginal du genre vaut -11,5 points chez les actifs (IC -24,1 à -0,7) et -16,6 points hors population active (IC -25,6 à -7,2). La différence n'est pas significative (odds ratio de l'interaction 0,78, p = 0,47).

**Lecture.** Les femmes hors de la population active sont le groupe le plus nombreux et le moins bancarisé : elles forment la moitié des adultes sans compte. C'est ce volume qui justifie de les cibler. L'inactivité ne crée pas un handicap propre aux femmes : elle s'ajoute à l'écart de genre.

### 5.5 Raisons citées par les adultes sans compte en institution financière

Question posée seulement aux personnes sans compte ; plusieurs réponses possibles.

| Raison | Ensemble (%) | Femmes (%) | Hommes (%) | n |
| --- | ---: | ---: | ---: | ---: |
| Pas assez d'argent | 76 | 79 | 71 | 546 |
| Un membre de la famille a déjà un compte | 25 | 26 | 25 | 517 |
| Services trop chers | 21 | 18 | 26 | 503 |
| Institutions financières trop éloignées | 18 | 21 | 14 | 542 |
| Pas confiance dans les institutions | 14 | 12 | 18 | 503 |
| Pas les documents nécessaires | 9 | 6 | 14 | 544 |

---

## 6. Limites

- **Erreur écologique.** Les constats 1 à 4 portent sur des territoires, les constats 6 et 7 sur des individus. On ne déduit pas le comportement d'un habitant du ratio de sa province. Au niveau individuel, le Findex ne détecte pas d'effet « rural » propre (IC de -9 à +6 points), alors que les provinces rurales sont moins équipées : les deux lectures ne portent pas sur la même unité, et l'absence d'effet détecté n'est pas la preuve d'une absence d'effet.
- **Localisation comptable.** Comptes, dépôts et crédits sont rattachés au guichet, pas au domicile du client ni au lieu de l'investissement. La concentration des crédits à Casablanca reflète en partie la localisation des sièges et des grandes entreprises. Les provinces périurbaines sont sous-estimées.
- **Périmètre.** Banques conventionnelles seulement (les banques participatives ont 210 guichets en 2025). Ni microcrédit, ni paiement mobile, ni réseau d'agents de paiement.
- **Dénominateurs et ruptures.** Population totale résidente (pas adulte) fixée au RGPH 2024 pour toutes les années ; les comptes et encours par habitant ne comptent que les résidents (décision D4), mais les dépôts et crédits du tableau des guichets ne sont pas ventilés par résidence. Ruptures : 2015 absent, 2017 (tableau des comptes), 2022 (« autres comptes », exclus de la série principale), 2024 (dénominateur des taux BAM).
- **Findex.** 1 014 répondants, d'où des intervalles larges (environ ± 7 points sur l'effet du genre). Pas de plan de sondage dans le fichier public, pas de ventilation régionale. Les quintiles de revenu ne sont pas monotones (Q4 sous Q1, non significatif).
- **Causalité.** Aucun résultat n'est causal : ni l'effet du genre (qui peut refléter des normes, l'accès à l'emploi formel ou la répartition des comptes dans le ménage), ni le lien entre guichets et comptes.

---

## 7. Sources et reproduction

**Sources**
- **[BAM-loc]** Bank Al-Maghrib, « Ventilation, par localités, des guichets, des dépôts et des crédits par décaissement des banques », décembre 2016-2025 (2015 absent), banques conventionnelles ; comptes de dépôt par localité, décembre 2014-2024.
- **[BAM-cpt]** Bank Al-Maghrib, « Statistiques sur les comptes bancaires », fiches annuelles 2020-2025 (`data/manual/bkam_profil_national.csv`, origine de chaque valeur tracée).
- **[HCP]** HCP, population légale RGPH 2024.
- **[Findex]** Banque mondiale, Global Findex 2025, microdonnées Maroc (MAR_2024_FINDEX_v02_M), Microdata Library, catalogue 7949. Codage des variables vérifié sur les pages variables du catalogue.
- **[data.gov]** data.gov.ma, implantation bancaire 2022 et 2025 (licence ODbL).

**Reproduire**
```
python run_pipeline.py --offline
python notebooks/build_notebook.py
```
La première commande reconstruit les données, la seconde exécute le notebook et régénère `resultats/phase3/tables/` et `resultats/phase3/figures/`. Ce dossier ne contient que des agrégats (régions, provinces, villes, séries nationales, coefficients de modèle) : aucune table BAM par localité ni microdonnée Findex.
