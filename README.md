# Challenge TelcomCI — prédiction des départs

Prédire si un collaborateur quitte TelcomCI dans les 6 mois suivant la date de référence (métrique : F1).

## Organisation

```
data/raw/            fichiers d'origine (jamais modifiés)
data/processed/      copie nettoyée pour consultation (python -m src.cleaning), jamais lue par le modèle
src/cleaning.py      nettoyage : salaires, dates, catégories, valeurs impossibles
src/features.py      variables calculées à la date_reference
src/validation.py    validation temporelle (3 dates) + choix du seuil F1
src/ensemble.py      mélange de modèles par les rangs
src/train.py         Pipeline sklearn, entraînement, prédiction du test
src/versions.py      description exacte de chaque version soumise (v01 à v10)
src/reproduce.py     régénère toutes les versions et vérifie qu'elles sont identiques
src/versions_colonnes.json   colonnes figées de chaque version soumise
src/essai.py         teste une nouvelle piste contre la v08, sans rien écrire
src/viz.py           style graphique commun aux notebooks
src/submit.py        écriture ET vérification du CSV de soumission
src/figures.py       exporte les graphiques des notebooks vers reports/figures/
reports/figures/     graphiques prêts pour le rapport et la présentation (python -m src.figures)
notebooks/00_lancer_pipeline_colab.ipynb   génère les soumissions sur Colab
notebooks/01_exploration.ipynb   qualité des données et décisions de nettoyage
notebooks/02_analyse_rh.ipynb    diagnostic RH : effectifs, masse salariale, absentéisme, turnover
notebooks/03_modelisation.ipynb  validation, modèles, seuil, interprétation, limites
notebooks/04_nouvelle_piste.ipynb  brouillon pour tester une idée (ne touche à rien)
usage_ia.md          trace de l'usage de l'IA
submissions/         fichiers soumis
journal_soumissions.csv   une ligne par soumission (compléter f1_public et decision)
```

## Ordre de lecture

01 exploration → 02 analyse RH → 03 modélisation. Chaque notebook appelle le code de `src/`.

## Lancer

```bash
pip install -r requirements-lock.txt   # versions exactes : indispensable pour reproduire la v02 (LightGBM)
python -m src.train --version v08     # soumission finale -> submissions/v08_logreg_s63.csv
python -m src.train --version v03     # n'importe quelle version passée (v01 à v08)
python -m src.reproduce               # vérifie que les 8 versions se régénèrent à l'identique
```

Chaque version est décrite dans `src/versions.py` (modèle, régularisation, variables utilisées, taux). Le code a évolué, mais relancer une ancienne version redonne **exactement** le fichier soumis à l'époque : `src/reproduce.py` le vérifie ligne par ligne. Même fichier = même score sur la plateforme. Ajouter `--sans-journal` pour ne pas écrire de ligne en double dans le journal.

**Versions des librairies.** Les régressions logistiques (v01, v03 à v08) se reproduisent avec n'importe quelle version récente. La v02 contient LightGBM, dont les résultats peuvent changer d'une version à l'autre : avec d'autres versions, environ 30 de ses 1 507 prédictions diffèrent. `requirements-lock.txt` fixe les versions exactes utilisées pour les soumissions.

## Tester une nouvelle piste

1. Tester l'idée dans `notebooks/04_nouvelle_piste.ipynb` (fonction `comparer()`) : rien n'est écrit sur le disque.
2. Si le verdict est « prometteuse » (gain moyen ≥ 0,005, pas de recul sur juin 2024), vérifier avec `robustesse()` que le gain reste positif pour C = 0,003 / 0,005 / 0,01. Si oui : ajouter la variable dans `src/features.py` (sans modifier les variables existantes), puis une entrée `"v11"` dans `VERSIONS` (`src/versions.py`).
3. `python -m src.reproduce` : v01 à v10 doivent rester `True`.
4. `python -m src.train --version v11` : écrit le fichier et une ligne du journal.
5. Soumettre, puis remplir `f1_public` et `decision` dans `journal_soumissions.csv`.
6. `python -m src.versions --figer v11` : fige ses colonnes pour toujours.

## Choix méthodologiques

- **Validation temporelle** : le test est la date 2024-12-31. On valide sur 2023-06, 2023-12 et 2024-06,
  chaque fois avec un modèle entraîné uniquement sur les dates précédentes.
- **Pipeline sklearn** : imputation, encodage et normalisation n'apprennent que sur les données d'entraînement.
- **Seuil** : choisi sur la validation pour maximiser le F1, puis transféré au test sous forme de taux de 1 prédits.
- **Comparaisons aux collègues (v03)** : salaire comparé à la médiane du même poste (et grade), engagement comparé à la moyenne du département, calculés dans chaque photo sans utiliser la cible.
- **Régularisation forte (v03)** : `C = 0,005` ; v01 et v02 utilisaient `C = 0,3` et n'avaient pas les comparaisons aux collègues.
- **Anomalies de saisie (v04)** : 4 indicateurs repérés avant nettoyage (salaire en texte, date JJ/MM/AAAA, code DEPT ou contrat mal écrit, ville ou niveau mal écrit). Les lignes mal saisies partent moins (6 % contre 10 %, stable sur les 5 dates) : artefact du circuit de saisie, utile au modèle mais sans interprétation RH.
- **Contagion des départs (v05)** : taux de départ du département à la date précédente (`add_contagion`). Inspiré de la recherche RH (Felps et al., 2009) ; sans fuite, car les départs de la photo précédente sont connus à la date courante.
- **Retrait (v08)** : `abs_1j_recentes` = nombre de mois, parmi les 3 derniers, avec une absence d'un seul jour (souvent des entretiens d'embauche). Ajoutée en plus des autres absences : la v07, qui les remplaçait, a perdu des absentéistes lourds et reculé au public. Le taux de 1 est fixé à celui de la v05 (`--taux 0.17094`) pour ne changer que le classement des personnes.
- **Reproduire la v05** : v08 sans `abs_1j_recentes`, sans `--taux`.
- **Reproduire la v04** : v05 sans `turnover_dep_prec`.
- **Reproduire la v03** : la v03 correspond à la v04 sans ces 4 indicateurs.
- **Variables exclues** : `taille_departement` (dérive entre train et test) et le mois de référence (constant dans le test).

## Résultats (validation locale)

| Version | Modèle | F1 local | F1 par date (2023-06 / 2023-12 / 2024-06) | F1 public |
|---|---|---|---|---|
| v01 | Régression logistique | 0,295 | 0,298 / 0,315 / 0,275 | 0,322 |
| — | LightGBM seul (non soumis) | 0,278 | 0,247 / 0,312 / 0,269 | — |
| v02 | Mélange 70 % logreg + 30 % LightGBM (rangs) | 0,303 | 0,292 / 0,335 / 0,281 | 0,335 |
| v03 | Logreg régularisée (C = 0,005) + comparaisons aux collègues | 0,316 | 0,296 / 0,335 / 0,314 | 0,352 |
| v04 | v03 + 4 indicateurs d'anomalie de saisie | 0,319 | 0,300 / 0,341 / 0,315 | 0,354 |
| v05 | v04 + contagion (turnover du département à la date précédente) | 0,323 | 0,309 / 0,330 / 0,328 | 0,364 |
| v06 | v05 + contagion par niveau de poste (exploratoire) | 0,329 | 0,310 / 0,350 / 0,326 | ≤ 0,364 |
| v07 | v05 avec les 9 absences remplacées par les absences d'un jour (exploratoire) | 0,324 | 0,300 / 0,341 / 0,329 | 0,342 |
| **v08** | **v05 + absences d'un jour récentes, taux de la v05 (17,1 %)** | 0,322* | 0,302 / 0,347 / 0,316* | **0,366** |
| v09 | v08 avec C = 0,01 (exploratoire : mesure du bruit du public) | 0,324* | 0,296 / 0,359 / 0,316* | 0,364 |
| v10 | v08 avec 18 % de 1 (exploratoire : mesure du bruit du public) | 0,324* | 0,306 / 0,343 / 0,322* | 0,350 |

**Bruit du classement public (v09, v10)** : deux variantes équivalentes à la v08 en validation (0,324) obtiennent 0,364 et 0,350 au public. Un écart public de 0,016 apparaît donc entre fichiers de même qualité : les écarts de quelques millièmes au public ne sont pas significatifs, et la v08 reste la version finale.

\* F1 calculés au taux fixe de 17,1 % ; la v05 au même taux donne 0,302 / 0,335 / 0,311.


## Pistes testées sans succès

Plus de 20 pistes ont été évaluées après la v03 (LightGBM simplifié ou contraint, mélanges, bagging, splines, interactions, encodage par la cible, pondération des dates…). Les versions retenues sont v04 (anomalies de saisie), v05 (contagion) et v08 (absences d'un jour). Leçon de la v07 : un gain local très faible ne suffit pas, il faut comprendre ce que la nouvelle version retire. Le détail est dans `notebooks/03_modelisation.ipynb`, section 9.
