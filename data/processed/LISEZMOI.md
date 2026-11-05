# data/processed

Données nettoyées, **pour consultation seulement** (Excel, dashboard).

Ce dossier est vide au départ, c'est normal : le modèle ne lit jamais ces fichiers.
Il nettoie toujours les fichiers bruts de `data/raw/` lui-même, avec `clean()`
(voir `src/train.py`, fonction `load()`). Ainsi, une modification du nettoyage
s'applique automatiquement partout, sans risque d'utiliser une vieille copie.

Pour remplir ce dossier :

    python -m src.cleaning

Résultat : `telcopeople_train_clean.csv` et `telcopeople_test_clean.csv`.
Ces CSV ne sont pas versionnés (`.gitignore`) : on les régénère quand on veut.