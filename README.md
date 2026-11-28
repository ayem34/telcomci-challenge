# Challenge TelcomCI — prédiction des départs

Prédire si un collaborateur quitte TelcomCI dans les 6 mois suivant la date de référence. Métrique : **F1** sur la classe « départ ».

**Résultat final : la v08**, une régression logistique sur 43 variables, qui alerte les 17,1 % de salariés les plus à risque.
F1 en validation locale : **0,322** · F1 public : **0,366**.

**Équipe :** *Koffi Marc Joel ,Koffi Konan Evrard,Ayemou Bahe Marie laure* — Master 2 Data Science, IDSI / INP-HB.

---

## 1. Démarrage rapide

```bash
# 1. Récupérer le projet
git clone https://github.com/ayem34/telcomci-challenge.git
cd telcomci-challenge

# 2. Créer et activer un environnement virtuel
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate

# 3. Installer les dépendances (versions exactes)
pip install -r requirements-lock.txt

# 4. Placer les données (voir section 3), puis générer la soumission finale
python -m src.train --version v08 --sans-journal
```
Le fichier produit est `submissions/v08_logreg_s63.csv`.

## 2. Dépendances

- **Python 3.11 ou plus** (projet testé avec Python 3.13).
- Librairies : pandas, numpy, scipy, scikit-learn, LightGBM, matplotlib, SHAP.
- Deux fichiers :
  - `requirements-lock.txt` : versions **exactes** utilisées pour les soumissions. À utiliser pour reproduire les fichiers soumis à l'identique.
  - `requirements.txt` : versions **minimales**, suffisantes pour lire et modifier le code.

Les régressions logistiques (v01, v03 à v16) se reproduisent avec n'importe quelle version récente. La v02 contient LightGBM, dont les résultats changent d'une version à l'autre : avec d'autres versions, environ 30 de ses 1 507 prédictions diffèrent.

## 3. Données

Les données du challenge **ne sont pas sur GitHub** (exclues par `.gitignore`). Avant de lancer quoi que ce soit, placer les trois fichiers fournis par l'organisateur dans `data/raw/` :

```
data/raw/telcopeople_train.csv
data/raw/telcopeople_test.csv
data/raw/telcopeople_data_dictionary.csv
```

Ces fichiers ne sont jamais modifiés. Le nettoyage se fait en mémoire à chaque exécution.

## 4. Organisation du projet

```
data/raw/                     données d'origine (à ajouter, jamais modifiées)
data/processed/               copie nettoyée pour consultation (python -m src.cleaning), jamais lue par le modèle

src/                          tout le code réutilisable, appelé par les notebooks
  cleaning.py                 nettoyage : salaires, dates, catégories, valeurs impossibles
  features.py                 variables calculées à la date de référence (43 dans la v08)
  validation.py               validation temporelle (3 dates) + recherche du seuil qui maximise le F1
  train.py                    Pipeline sklearn, entraînement, prédiction du test
  ensemble.py                 mélange de modèles par les rangs
  versions.py                 description exacte de chaque version soumise
  versions_colonnes.json      colonnes figées de chaque version soumise
  reproduce.py                régénère toutes les versions et vérifie qu'elles sont identiques
  essai.py                    teste une nouvelle piste contre la v08, sans rien écrire
  submit.py                   écriture ET vérification du CSV de soumission
  viz.py                      style graphique commun aux notebooks
  figures.py                  exporte les graphiques vers reports/figures/

notebooks/
  00_lancer_pipeline_colab.ipynb   générer les soumissions sur Google Colab
  01_exploration.ipynb             qualité des données et décisions de nettoyage
  02_analyse_rh.ipynb              diagnostic RH : effectifs, salaires, absentéisme, turnover, hypothèses
  03_modelisation.ipynb            validation, modèles, seuil, interprétation, limites
  04_nouvelle_piste.ipynb          brouillon pour tester une idée (ne touche à rien)
  05_investigation_v08.ipynb       analyse détaillée de la v08 : erreurs, stabilité, pistes d'amélioration

reports/figures/              graphiques prêts pour le rapport et la présentation
submissions/                  fichiers soumis sur la plateforme
journal_soumissions.csv       une ligne par soumission (score public et décision)
usage_ia.md                   trace de l'usage de l'IA
```

## 5. Ordre de lecture

1. **`01_exploration`** : comprendre les données et ce qui a été nettoyé.
2. **`02_analyse_rh`** : le diagnostic RH, qui répond aux questions métier du challenge.
3. **`03_modelisation`** : comment le modèle a été construit, validé et interprété.
4. **`05_investigation_v08`** (pour aller plus loin) : pourquoi la v08 n'a pas été dépassée.

Chaque notebook appelle le code de `src/` : il suffit de les exécuter dans l'ordre (`Kernel > Restart & Run All`), une fois les données placées.

## 6. Principales étapes d'exécution

| Objectif | Commande | Résultat |
|---|---|---|
| Soumission finale | `python -m src.train --version v08` | `submissions/v08_logreg_s63.csv` + une ligne dans le journal |
| Une version passée | `python -m src.train --version v03` | le fichier soumis à l'époque, à l'identique |
| Vérifier toutes les versions | `python -m src.reproduce` | `True` pour chaque version |
| Copie nettoyée des données | `python -m src.cleaning` | fichiers dans `data/processed/` |
| Graphiques du rapport | `python -m src.figures` | fichiers dans `reports/figures/` |

Ajouter `--sans-journal` à `src.train` pour ne pas écrire de ligne en double dans le journal.

Chaque version est décrite dans `src/versions.py` (modèle, régularisation, variables, part d'alertes). Le code a évolué, mais relancer une ancienne version redonne **exactement** le fichier soumis à l'époque : `src/reproduce.py` le vérifie ligne par ligne. Même fichier = même score sur la plateforme.

## 7. Choix méthodologiques

- **Validation temporelle** : le test est la date 2024-12-31. On valide sur 2023-06, 2023-12 et 2024-06, chaque fois avec un modèle entraîné uniquement sur les dates précédentes.
- **Pipeline sklearn** : imputation, encodage et normalisation n'apprennent que sur les données d'entraînement.
- **Seuil** : tous les seuils de 0,05 à 0,95 sont testés sur la validation ; celui qui maximise le F1 (0,63) alerte 17,1 % des salariés. Pour le test, on transfère cette **part d'alertés**, pas le chiffre 0,63, car le modèle réentraîné sur toutes les données produit des scores décalés.
- **Comparaisons aux collègues (v03)** : salaire comparé à la médiane du même poste (et grade), engagement comparé à la moyenne du département, calculés dans chaque photo sans utiliser la cible.
- **Régularisation forte (v03)** : `C = 0,005` ; v01 et v02 utilisaient `C = 0,3`.
- **Anomalies de saisie (v04)** : 4 indicateurs repérés avant nettoyage (salaire en texte, date JJ/MM/AAAA, code mal écrit, libellé mal écrit). Les lignes mal saisies partent moins (6 % contre 10 %, stable sur les 5 dates) : artefact du circuit de saisie, utile au modèle mais sans interprétation RH.
- **Contagion des départs (v05)** : taux de départ du département à la date précédente. Inspiré de la recherche RH (Felps et al., 2009) ; sans fuite, car ces départs sont connus à la date courante.
- **Retrait (v08)** : `abs_1j_recentes` = nombre de mois, parmi les 3 derniers, avec une absence d'un seul jour (souvent des entretiens d'embauche). Ajoutée en plus des autres absences : la v07, qui les remplaçait, a perdu des absentéistes lourds et reculé au public. La part d'alertés est fixée à celle de la v05 (17,1 %) pour ne changer que le classement des personnes.
- **Variables exclues** : `taille_departement` (dérive entre train et test), le mois de référence (constant dans le test) et le genre (risque de discrimination).

## 8. Résultats

| Version | Modèle | F1 local | F1 par date (2023-06 / 2023-12 / 2024-06) | F1 public |
|---|---|---|---|---|
| v01 | Régression logistique | 0,295 | 0,298 / 0,315 / 0,275 | 0,322 |
| v02 | Mélange 70 % logreg + 30 % LightGBM (rangs) | 0,303 | 0,292 / 0,335 / 0,281 | 0,335 |
| v03 | Logreg régularisée (C = 0,005) + comparaisons aux collègues | 0,316 | 0,296 / 0,335 / 0,314 | 0,352 |
| v04 | v03 + 4 indicateurs d'anomalie de saisie | 0,319 | 0,300 / 0,341 / 0,315 | 0,354 |
| v05 | v04 + contagion des départs | 0,323 | 0,309 / 0,330 / 0,328 | 0,364 |
| v06 | v05 + contagion par niveau de poste (exploratoire) | 0,329 | 0,310 / 0,350 / 0,326 | ≤ 0,364 |
| v07 | v05, absences remplacées par les absences d'un jour (exploratoire) | 0,324 | 0,300 / 0,341 / 0,329 | 0,342 |
| **v08** | **v05 + absences d'un jour récentes, 17,1 % d'alertés** | **0,322\*** | **0,302 / 0,347 / 0,316\*** | **0,366** |
| v09 | v08 avec C = 0,01 | 0,324\* | 0,296 / 0,359 / 0,316\* | 0,364 |
| v10 | v08 avec 18 % d'alertés | 0,324\* | 0,306 / 0,343 / 0,322\* | 0,350 |
| v12 | v08 avec C = 0,003 | 0,322\* | 0,296 / 0,347 / 0,322\* | 0,368 |
| v13 | v08 avec 15 % d'alertés | 0,309\* | 0,283 / 0,350 / 0,294\* | 0,331 |
| v14 | v08 avec 19 % d'alertés | 0,318\* | 0,295 / 0,337 / 0,322\* | 0,354 |
| v15 | v08 moyennée sur C = 0,003 / 0,005 / 0,01 | 0,324\* | 0,302 / 0,353 / 0,316\* | 0,367 |
| v16 | v15 avec 16,5 % d'alertés | 0,325\* | 0,309 / 0,349 / 0,318\* | 0,354 |

\* F1 calculés en alertant une part fixe de salariés à chaque date (comme au test). Les versions v01 à v07 sont mesurées au meilleur seuil, ce qui est un peu plus flatteur. Les versions v09 à v16 sont exploratoires : elles servent à mesurer le bruit du classement public. La v11 a été préparée mais jamais soumise.

**Pourquoi la v08 reste la version finale.** Les variantes v09 à v16 sont équivalentes à la v08 en validation (écart de 0,003 au plus), mais leurs scores publics varient de 0,331 à 0,368. Le classement public ne porte que sur une partie du test (environ 600 salariés), où un seul départ bien ou mal classé change le F1 d'environ 0,002 à 0,003. La v12 (0,368) ne dépasse la v08 (0,366) que d'une personne : ce n'est pas une amélioration démontrée. La v08 reste donc la version finale.

## 9. Tester une nouvelle piste

1. Tester l'idée dans `notebooks/04_nouvelle_piste.ipynb` (fonction `comparer()`) : rien n'est écrit sur le disque.
2. Règle d'acceptation : gain moyen ≥ 0,005, au moins 2 dates sur 3 en hausse, pas de recul sur juin 2024, et gain positif pour C = 0,003 / 0,005 / 0,01 (fonction `robustesse()`).
3. Si la règle est respectée : ajouter la variable dans `src/features.py` (sans modifier les variables existantes), puis une entrée `"v17"` dans `VERSIONS` (`src/versions.py`).
4. `python -m src.reproduce` : toutes les versions existantes doivent rester `True`.
5. `python -m src.train --version v17` : écrit le fichier et une ligne du journal.
6. Soumettre, puis remplir `f1_public` et `decision` dans `journal_soumissions.csv`.
7. `python -m src.versions --figer v17` : fige ses colonnes pour toujours.

## 10. Pistes testées sans succès

Environ 150 pistes ont été évaluées après la v03 : LightGBM simplifié ou contraint, mélanges de modèles, bagging, splines, interactions, encodage par la cible, pondération des dates, nouveaux seuils d'engagement, croisement salaire × engagement, traitement des salaires manquants, type de contrat… Aucune ne respecte la règle d'acceptation. Le détail est dans `notebooks/03_modelisation.ipynb` (section 9) et `notebooks/05_investigation_v08.ipynb`.

## 11. Livrables

| Livrable | Emplacement |
|---|---|
| Notebooks | `notebooks/` |
| Code | `src/` |
| Soumission finale | `submissions/v08_logreg_s63.csv` |
| Rapport | *(à compléter)* |
| Présentation | *(à compléter)* |
| Tableau de bord Power BI | *(à compléter)* |