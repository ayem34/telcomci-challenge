"""Définition de CHAQUE version soumise, pour pouvoir la régénérer à l'identique.

Le code évolue (nouvelles variables, nouveaux réglages), mais une version déjà
soumise ne doit jamais changer. Chaque version est donc décrite ici par :
  - model : le modèle ("logreg" ou "ensemble")
  - C     : la régularisation de la régression logistique
  - drop  : les variables du code actuel qu'elle n'utilisait PAS encore
  - extra : une variable exploratoire qui n'a pas été gardée ensuite (v06)
  - taux  : la part de 1 imposée sur le test (None = celle trouvée en validation)

Exemple : la v03 = le code actuel SANS les anomalies de saisie (v04), SANS la
contagion (v05) et SANS les absences d'un jour (v08), avec C = 0,005.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.features import add_contagion, build_features

COLLEGUES = ["salaire_vs_poste", "salaire_vs_poste_grade", "engagement_vs_dep",
             "min_engagement", "engagement_x_ecart"]                                   # ajoutées en v03
ANOMALIES = ["anom_salaire_texte", "anom_date", "anom_codes", "anom_libelles"]         # ajoutées en v04
CONTAGION = ["turnover_dep_prec"]                                                      # ajoutée en v05
ABS_1J = ["abs_1j_recentes"]                                                           # ajoutée en v08
ABSENCES_V01 = ["jours_abs_6m", "jours_abs_3m_recents", "tendance_abs", "abs_non_just_6m",
                "part_non_just", "nb_abs_6m", "mois_avec_abs", "jours_depuis_derniere_abs",
                "jamais_absent"]                                                       # retirées par la v07

VERSIONS = {
    "v01": dict(model="logreg", C=0.3, drop=COLLEGUES + ANOMALIES + CONTAGION + ABS_1J),
    "v02": dict(model="ensemble", C=0.3, drop=COLLEGUES + ANOMALIES + CONTAGION + ABS_1J),
    "v03": dict(model="logreg", C=0.005, drop=ANOMALIES + CONTAGION + ABS_1J),
    "v04": dict(model="logreg", C=0.005, drop=CONTAGION + ABS_1J),
    "v05": dict(model="logreg", C=0.005, drop=ABS_1J),
    "v06": dict(model="logreg", C=0.005, drop=ABS_1J, extra="contagion_niveau"),      # exploratoire
    "v07": dict(model="logreg", C=0.005, drop=ABSENCES_V01),                           # exploratoire
    "v08": dict(model="logreg", C=0.005, drop=[], taux=0.17094),                        # finale
    # Exploratoires : mesurer le BRUIT du classement public. Mêmes variables que la v08,
    # F1 local équivalent (0,324) ; seules 14 à 18 prédictions du test changent.
    "v09": dict(model="logreg", C=0.01, drop=[], taux=0.17094),                        # v08 avec C = 0,01
    "v10": dict(model="logreg", C=0.005, drop=[], taux=0.18),                          # v08 avec 18 % de 1                    
    "v12": dict(model="logreg", C=0.003, drop=[], taux=0.17094),                       # exploratoire : v08 avec C = 0,003
    "v13": dict(model="logreg", C=0.005, drop=[], taux=0.15),                          # exploratoire : v08 avec 15 % de 1
    "v14": dict(model="logreg", C=0.005, drop=[], taux=0.19),                          # exploratoire : v08 avec 19 % de 1
    "v15": dict(model="logreg_multiC", C=0.005, drop=[], taux=0.17094),                # v08 moyennée sur C = 0,003 / 0,005 / 0,01
    "v16": dict(model="logreg_multiC", C=0.005, drop=[], taux=0.165),                  # v15 avec 16,5 % de 1 (moins d'alertes)
}


def add_contagion_niveau(X, df, history, min_effectif=15):
    """v06 (non retenue) : taux de départ du NIVEAU de poste (Manager, Analyste…) à la date précédente."""
    niveau = lambda d: d["poste"].str.split().str[0]
    dates = sorted(set(history["date_reference"]) | set(df["date_reference"]))
    prev = dict(zip(dates[1:], dates[:-1]))
    stats = history.assign(niv=niveau(history)).groupby(["date_reference", "niv"])["target"].agg(["mean", "size"])
    keys = zip(df["date_reference"].map(prev), niveau(df))
    X = X.copy()
    X["turnover_niveau_prec"] = [stats["mean"].get(k, np.nan) if stats["size"].get(k, 0) >= min_effectif
                                 else np.nan for k in keys]
    return X


# Colonnes FIGÉES de chaque version (dans l'ordre exact utilisé à la soumission).
# Ajouter une variable dans features.py ne change donc AUCUNE version existante :
# seule une nouvelle version, ajoutée ici et dans ce fichier, peut l'utiliser.
COLONNES = json.loads((Path(__file__).parent / "versions_colonnes.json").read_text(encoding="utf-8"))


def features_for(version: str, df: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """Variables exactes de la version demandée, pour df (train ou test)."""
    cfg = VERSIONS[version]
    X = add_contagion(build_features(df), df, history)
    if cfg.get("extra") == "contagion_niveau":
        X = add_contagion_niveau(X, df, history)
    if version in COLONNES:                      # version déjà figée : colonnes exactes
        return X[COLONNES[version]]
    return X.drop(columns=cfg["drop"])           # nouvelle version : variables actuelles moins drop


def figer(version: str) -> None:
    """Enregistre les colonnes exactes d'une version qui vient d'être soumise.

    Usage : python -m src.versions --figer v09
    À faire UNE fois, juste après la soumission ; ensuite, plus aucune
    modification de features.py ne pourra changer cette version.
    """
    from src.train import load
    if version in COLONNES:
        print(f"{version} est déjà figée ({len(COLONNES[version])} colonnes) : rien à faire.")
        return
    train, _ = load()
    COLONNES[version] = list(features_for(version, train, history=train).columns)
    path = Path(__file__).parent / "versions_colonnes.json"
    path.write_text(json.dumps(COLONNES, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{version} figée : {len(COLONNES[version])} colonnes enregistrées dans {path.name}")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--figer", required=True, help="version à figer, par exemple v09")
    figer(p.parse_args().figer)
