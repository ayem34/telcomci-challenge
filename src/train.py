"""Entraînement, comparaison des modèles et génération de la soumission.

Usage (depuis la racine du projet) :
    python -m src.train --version v08          # régénère la version finale
    python -m src.train --version v03          # régénère n'importe quelle version passée
Chaque version est décrite dans src/versions.py : relancer une ancienne version
redonne exactement le fichier soumis à l'époque (vérifié par src/reproduce.py).

Étapes :
  1. charger + nettoyer + créer les features (train et test, même code)
  2. validation temporelle sur 3 dates -> F1 et seuil optimal
  3. réentraîner sur TOUT le train, prédire le test avec ce seuil
  4. vérifier et écrire le CSV, ajouter une ligne au journal
"""
import argparse
import datetime as dt
import os

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.cleaning import clean
from src.ensemble import RankBlend
from src.features import CAT_COLS
from src.versions import VERSIONS, features_for
from src.submit import write_submission
from src.validation import best_threshold, f1_by_date, out_of_fold_scores

SEED = 42
RAW = "data/raw"


def load():
    train = clean(pd.read_csv(f"{RAW}/telcopeople_train.csv"))
    test = clean(pd.read_csv(f"{RAW}/telcopeople_test.csv"))
    return train, test


def make_model(name: str, num_cols, cat_cols, C: float = 0.005):
    """Préparation + modèle dans UN Pipeline : tout ce qui apprend (médianes,
    catégories, échelle) n'apprend que sur les données passées à fit()."""
    if name == "ensemble":
        # Réutilise les deux Pipelines ci-dessous 
        return RankBlend([make_model("logreg", num_cols, cat_cols, C),
                          make_model("lgbm", num_cols, cat_cols)], weights=[0.7, 0.3])
    if name == "logreg_multiC":
        # Moyenne des rangs de trois régressions voisines (C = 0,003 / 0,005 / 0,01) :
        # même modèle que la v08, mais moins dépendant du choix exact de C
        return RankBlend([make_model("logreg", num_cols, cat_cols, c) for c in (0.003, 0.005, 0.01)],
                         weights=[1 / 3, 1 / 3, 1 / 3])
    if name == "logreg":
        num = Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                        ("sc", StandardScaler())])
        # C petit = régularisation forte : le signal est faible et les variables
        # sont corrélées ; un modèle « prudent » généralise mieux (v03 : C 0.3 -> 0.005)
        clf = LogisticRegression(class_weight="balanced", C=C, max_iter=3000)
    elif name == "lgbm":
        # LightGBM gère les NaN lui-même : pas d'imputation ni de normalisation
        num = "passthrough"
        clf = LGBMClassifier(n_estimators=400, learning_rate=0.02, num_leaves=15,
                             min_child_samples=40, subsample=0.8, subsample_freq=1,
                             colsample_bytree=0.7, reg_lambda=2.0,
                             class_weight="balanced", random_state=SEED, verbose=-1)
    else:
        raise ValueError(f"Modèle inconnu : {name}")

    cat = Pipeline([("imp", SimpleImputer(strategy="constant", fill_value="Inconnu")),
                    ("ohe", OneHotEncoder(handle_unknown="ignore", min_frequency=20))])
    prep = ColumnTransformer([("num", num, num_cols), ("cat", cat, cat_cols)])
    return Pipeline([("prep", prep), ("clf", clf)])


def log_journal(row: dict, path="journal_soumissions.csv"):
    pd.DataFrame([row]).to_csv(path, mode="a", index=False, header=not os.path.exists(path))


def main(version: str, taux_fixe: float | None = None, out_dir: str = "submissions", journal: bool = True):
    cfg = VERSIONS[version]
    model_name = cfg["model"]
    if taux_fixe is None:
        taux_fixe = cfg.get("taux")
    train, test = load()
    # Contagion : seul calcul qui utilise des départs PASSÉS, d'où l'historique = train
    X = features_for(version, train, history=train)
    X_test = features_for(version, test, history=train)
    y, dates = train["target"], train["date_reference"]
    num_cols = [c for c in X.columns if c not in CAT_COLS]

    model = make_model(model_name, num_cols, CAT_COLS, C=cfg["C"])

    # --- Validation temporelle ---
    proba = out_of_fold_scores(model, X, y, dates)
    seen = ~np.isnan(proba)
    seuil, f1_val = best_threshold(y[seen], proba[seen])
    par_date = f1_by_date(y.to_numpy(), proba, dates, seuil)
    print(f"[{model_name}] F1 validation = {f1_val:.4f} | seuil = {seuil:.2f}")
    print(f"[{model_name}] F1 par date    = {par_date}")
    print(f"[{model_name}] part de 1 prédits en validation = {(proba[seen] >= seuil).mean():.3f}")

    # --- Modèle final : tout le train ---
    final = model.fit(X, y)
    proba_test = final.predict_proba(X_test)[:, 1]
    # Réentraîné sur plus de données, le modèle produit des probabilités un peu
    # décalées : le même seuil brut peut prédire beaucoup plus de 1.
    # On transfère donc le TAUX de 1 trouvé en validation plutôt que le seuil brut.
    taux = float((proba[seen] >= seuil).mean())
    if taux_fixe is not None:
        # v08 : on garde le taux de la v05 (17,1 %) pour ne changer QUE le classement des personnes
        print(f"[{model_name}] taux fixé à {taux_fixe:.4f} (au lieu de {taux:.4f})")
        taux = taux_fixe
    seuil_test = float(np.quantile(proba_test, 1 - taux))
    pred = (proba_test >= seuil_test).astype(int)
    print(f"[{model_name}] part de 1 prédits sur le test   = {pred.mean():.3f}")

    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/{version}_{model_name}_s{int(round(seuil * 100)):02d}.csv"
    write_submission(test["id"], pred, path)
    print(f"Soumission valide écrite : {path}")

    if journal:
        log_journal({"date": dt.date.today().isoformat(), "version": version,
                     "modele": model_name, "f1_local": round(f1_val, 4), "seuil": round(seuil, 2),
                     "seuil_test": round(seuil_test, 3),
                     "f1_par_date": str(par_date), "part_1_test": round(pred.mean(), 3),
                     "fichier": path, "f1_public": "", "decision": ""})
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--version", default="v08", choices=list(VERSIONS))
    p.add_argument("--taux", type=float, default=None, help="part de 1 à prédire sur le test (par défaut : celle de la version)")
    p.add_argument("--sans-journal", action="store_true", help="ne pas ajouter de ligne au journal")
    a = p.parse_args()
    main(a.version, a.taux, journal=not a.sans_journal)
