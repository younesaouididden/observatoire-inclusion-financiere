# Licence des données publiées

Le **code** de ce dépôt est sous licence MIT (fichier [LICENSE](LICENSE)).

Les **indicateurs calculés** publiés dans ce dépôt sont mis à disposition sous la licence
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) :

- `dashboard/data/` : tables du tableau de bord (ratios, parts, agrégats régionaux et provinciaux, estimations du modèle Findex, métadonnées) ;
- `dashboard/geo/` : contours des régions et des provinces (dérivés d'OpenStreetMap, déjà sous ODbL) ;
- `resultats/phase3/tables/` : tables de résultats de l'analyse ;
- les chiffres de la note de synthèse (`resultats/phase4/`) et du tableau de bord.

Vous pouvez les copier, les modifier et les redistribuer, à condition de citer les sources ci-dessous, de
partager sous la même licence toute base de données qui en dérive, et de ne pas en restreindre l'accès par des
mesures techniques.

L'ODbL n'accorde que les droits de l'auteur de ce dépôt. Elle ne lève pas les conditions des producteurs des
données : pour un usage commercial d'indicateurs dérivés des statistiques de Bank Al-Maghrib, la Charte de
diffusion de Bank Al-Maghrib demande son autorisation écrite.

## Chiffres nationaux de Bank Al-Maghrib cités tels quels

`data/manual/bkam_profil_national.csv` reprend 182 valeurs nationales publiées par Bank Al-Maghrib dans ses
fiches « Statistiques sur les comptes bancaires » (taux de détention par sexe et par âge, titulaires, population adulte,
primo-bancarisés), avec pour chacune la fiche et la page d'origine. Ce ne sont pas des calculs de l'auteur :
ce fichier n'est pas couvert par l'ODbL. Il est versionné parce que ces fiches n'ont pas de tableau
téléchargeable et que le pipeline en a besoin. Ces chiffres restent soumis à la Charte de diffusion de
Bank Al-Maghrib : les citer avec la source et la date de la fiche.

## Attribution à reprendre

> Observatoire de l'inclusion financière au Maroc, calculs de l'auteur à partir de : Bank Al-Maghrib
> (ventilation par localités des guichets, dépôts et crédits ; ventilation par localités des comptes de dépôt ;
> statistiques sur les comptes bancaires), HCP (population légale du RGPH 2024), Banque mondiale (Global Findex
> 2025, Maroc, réf. MAR_2024_FINDEX_v02_M), data.gov.ma (Détail de l'implantation bancaire, ODbL 1.0),
> contours © contributeurs OpenStreetMap (paquet morocco-map 1.3.0, ODbL 1.0). Données téléchargées le
> 2 décembre 2026.

## Avertissement (Charte de diffusion des données de Bank Al-Maghrib)

Les indicateurs publiés ici sont des **données retraitées** : ratios, agrégations par province et par région,
séries corrigées des ruptures documentées dans `docs/decisions.md`. Bank Al-Maghrib n'est pas responsable de
ces retraitements ni des conclusions qui en sont tirées. La réutilisation est faite à des fins non commerciales,
conformément à la section V de la Charte de diffusion des données de Bank Al-Maghrib.

## Ce qui n'est pas publié

- les fichiers sources bruts (PDF et tableaux Bank Al-Maghrib, fichiers HCP et data.gov.ma) : le pipeline les
  retélécharge depuis les sites officiels (`python run_pipeline.py`) ;
- les tables Bank Al-Maghrib par localité, recopiées ou recalculables (le tableau des villes publie un ratio
  arrondi, sans la population de la commune) ;
- les microdonnées du Global Findex, que les conditions de la Banque mondiale interdisent de redistribuer :
  seuls des taux pondérés et des coefficients estimés sont publiés.

Remarque : dans les provinces où une seule localité concentre les dépôts et les crédits ventilés par BAM, le
total provincial publié est égal au chiffre de cette localité. Ce niveau d'agrégation (province) est celui que
la règle de publication du projet autorise (décision du 2 décembre 2026, `docs/sources.md`).
