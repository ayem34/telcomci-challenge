"""Nettoyage commun des données TelcoPeople.

Règle : ce fichier n'APPREND rien des données (pas de moyenne, pas de médiane).
Il corrige seulement des formats et des erreurs évidentes, ligne par ligne.
On peut donc l'appliquer au train et au test sans risque de fuite.
"""
import numpy as np
import pandas as pd

DATE_COLS = [
    "date_reference", "date_naissance", "date_embauche",
    "date_derniere_promotion", "date_derniere_absence",
]

ABS_COLS = (
    [f"jours_abs_m{i}" for i in range(1, 7)]
    + [f"abs_non_just_m{i}" for i in range(1, 7)]
    + [f"nb_abs_m{i}" for i in range(1, 7)]
)


def parse_date(s: pd.Series) -> pd.Series:
    """Lit les deux formats présents : 2021-01-30 et 28/02/2019."""
    s = s.astype("object")
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    fr = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(fr)


def parse_salary(s: pd.Series) -> pd.Series:
    """'1 165 000 FCFA' -> 1165000.0 ; un salaire de 0 devient manquant."""
    txt = s.astype("object").astype(str).str.replace(r"[^\d.]", "", regex=True)
    num = pd.to_numeric(txt, errors="coerce")
    return num.where(num > 0)


def clean_text(s: pd.Series) -> pd.Series:
    """Supprime les espaces parasites ; garde les valeurs manquantes."""
    return s.astype("object").where(s.isna(), s.astype(str).str.strip())


VILLES = ["Abidjan", "Bouaké", "Yamoussoukro", "San-Pédro", "Korhogo"]
NIVEAUX = ["Bac+5", "Bac+3", "Bac+2", "Doctorat"]


def flag_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Repère les saisies non standard AVANT nettoyage (v04).

    Constat : les lignes mal saisies partent moins (environ 6 % contre 10 %),
    de façon stable sur les 5 dates. C'est un artefact du circuit de saisie,
    pas un comportement RH : utile au modèle, à ne pas interpréter comme une cause.
    """
    sal = df["salaire_mensuel"].astype(str)
    return pd.DataFrame({
        "anom_salaire_texte": ~sal.str.fullmatch(r"\d+(\.\d+)?"),
        "anom_date": df["date_naissance"].astype(str).str.contains("/")
                     | df["date_embauche"].astype(str).str.contains("/"),
        "anom_codes": df["departement"].astype(str).str.startswith("DEPT")
                      | ~df["contrat"].isin(["CDI", "CDD"]),
        "anom_libelles": (df["ville_affectation"].notna() & ~df["ville_affectation"].isin(VILLES))
                         | (df["niveau_etude"].notna() & ~df["niveau_etude"].isin(NIVEAUX)),
    }, index=df.index).astype(int)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Applique tout le nettoyage et renvoie une copie propre."""
    df = df.copy()

    # 0. Garder la trace des saisies non standard avant de les corriger
    df = df.join(flag_anomalies(df))

    # 1. Dates : un seul format
    for c in DATE_COLS:
        df[c] = parse_date(df[c])

    # 2. Salaire : texte -> nombre
    df["salaire_mensuel"] = parse_salary(df["salaire_mensuel"])
    # Erreur de saisie x10 (ratio ~10 avec le salaire de référence du grade) : on corrige
    ratio = df["salaire_mensuel"] / df["reference_salaire_grade"]
    df.loc[ratio > 5, "salaire_mensuel"] = df.loc[ratio > 5, "salaire_mensuel"] / 10

    # 3. Catégories : une seule écriture par valeur
    for c in ["genre", "ville_affectation", "departement", "poste",
              "niveau_etude", "contrat", "grade", "code_site", "source_sirh"]:
        df[c] = clean_text(df[c])

    df["ville_affectation"] = df["ville_affectation"].str.title()          # ABIDJAN -> Abidjan
    df["departement"] = df["departement"].str.replace("DEPT", "DEP", regex=False)
    df["contrat"] = df["contrat"].str.upper().str.replace(".", "", regex=False)  # C.D.I -> CDI
    df["niveau_etude"] = (
        df["niveau_etude"].str.upper().str.replace(" ", "", regex=False)
        .replace({"BAC2": "BAC+2"})
    )

    # 4. Valeurs impossibles -> manquantes (le modèle les traitera comme telles)
    for c in ["performance_actuelle", "performance_precedente",
              "engagement_actuel", "engagement_precedent"]:
        df[c] = df[c].where(df[c].between(1, 5))
    df.loc[df["date_embauche"] > df["date_reference"], "date_embauche"] = pd.NaT
    for c in [f"jours_abs_m{i}" for i in range(1, 7)]:
        df[c] = df[c].where(df[c] <= 31)

    return df




def exporter(dossier: str = "data/processed") -> None:
    """Écrit les données NETTOYÉES (train et test) pour les consulter (Excel, dashboard).

    Usage : python -m src.cleaning
    Ces fichiers sont seulement une copie de consultation : le modèle ne les lit
    jamais, il nettoie toujours les fichiers bruts lui-même (src/train.py, load()).
    """
    from pathlib import Path
    from src.train import load            # import ici : évite un import circulaire
    train, test = load()
    Path(dossier).mkdir(parents=True, exist_ok=True)
    for nom, df in [("train", train), ("test", test)]:
        chemin = Path(dossier) / f"telcopeople_{nom}_clean.csv"
        df.to_csv(chemin, index=False)
        print(f"{chemin} : {len(df)} lignes, {df.shape[1]} colonnes")


if __name__ == "__main__":
    exporter()