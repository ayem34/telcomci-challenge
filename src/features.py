"""Création des variables (features), toujours calculées à la date_reference.

Comme cleaning.py, ce fichier n'apprend rien des données : chaque feature
se calcule ligne par ligne. L'imputation et l'encodage, qui apprennent,
sont faits plus tard dans le Pipeline scikit-learn (voir train.py).
"""
import numpy as np
import pandas as pd

# Catégories gardées : poste et département (fort écart de taux de départ), contrat (raison métier :
# les CDD partent plus entre 9 mois et 2 ans). Ville, site, grade, niveau d'étude, source SIRH :
# testés sans gain en validation. Genre : exclu (risque de discrimination).
CAT_COLS = ["departement", "poste", "contrat"]


def _years(later: pd.Series, earlier: pd.Series) -> pd.Series:
    """Calcul la duree en annee."""
    return (later - earlier).dt.days / 365.25


def add_contagion(X: pd.DataFrame, df: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """Contagion des départs (v05) : taux de départ du département à la date PRÉCÉDENTE.

    Idée métier (Felps et al., 2009) : quand des collègues partent, ceux qui restent
    partent davantage (surcharge, signal négatif). Pas de fuite : les départs de la
    date précédente sont tous connus à la date courante (fenêtre de 6 mois = écart
    entre deux photos). `history` = données d'entraînement, avec la cible.
    """
    dates = sorted(set(history["date_reference"]) | set(df["date_reference"]))
    prev = dict(zip(dates[1:], dates[:-1]))
    rate = history.groupby(["date_reference", "departement"])["target"].mean()
    keys = zip(df["date_reference"].map(prev), df["departement"])
    X = X.copy()
    X["turnover_dep_prec"] = [rate.get(k, np.nan) for k in keys]
    return X


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Prend des données nettoyées, renvoie le tableau X prêt pour le Pipeline."""
    ref = df["date_reference"]
    X = pd.DataFrame(index=df.index)

    # --- Profil et carrière ---
    X["age"] = _years(ref, df["date_naissance"])
    X["anciennete"] = _years(ref, df["date_embauche"])
    X["jamais_promu"] = df["date_derniere_promotion"].isna().astype(int)
    X["annees_depuis_promo"] = _years(ref, df["date_derniere_promotion"])
    # Sans promotion : temps écoulé depuis l'embauche
    X["annees_sans_promo"] = X["annees_depuis_promo"].fillna(X["anciennete"])
    X["grade_num"] = df["grade"].str.extract(r"(\d)", expand=False).astype(float)

    # --- Rémunération ---
    X["salaire"] = df["salaire_mensuel"]
    X["log_salaire"] = np.log(df["salaire_mensuel"])
    X["ecart_salaire_grade"] = df["salaire_mensuel"] / df["reference_salaire_grade"] - 1
    X["evol_salaire_12m"] = df["salaire_mensuel"] / df["salaire_12m_avant"] - 1
    X["pas_de_salaire_12m"] = df["salaire_12m_avant"].isna().astype(int)

    # --- Performance et engagement ---
    for c in ["performance_actuelle", "performance_precedente",
              "engagement_actuel", "engagement_precedent"]:
        X[c] = df[c]
    X["delta_performance"] = df["performance_actuelle"] - df["performance_precedente"]
    X["delta_engagement"] = df["engagement_actuel"] - df["engagement_precedent"]

    # --- Absentéisme (m1 = mois le plus récent) ---
    jours = df[[f"jours_abs_m{i}" for i in range(1, 7)]]
    nonjust = df[[f"abs_non_just_m{i}" for i in range(1, 7)]]
    nb = df[[f"nb_abs_m{i}" for i in range(1, 7)]]
    X["jours_abs_6m"] = jours.sum(axis=1)
    X["jours_abs_3m_recents"] = jours.iloc[:, :3].sum(axis=1)
    X["tendance_abs"] = jours.iloc[:, :3].sum(axis=1) - jours.iloc[:, 3:].sum(axis=1)
    X["abs_non_just_6m"] = nonjust.sum(axis=1)
    X["part_non_just"] = X["abs_non_just_6m"] / X["jours_abs_6m"].replace(0, np.nan)
    X["nb_abs_6m"] = nb.sum(axis=1)
    X["mois_avec_abs"] = (jours > 0).sum(axis=1)
    X["jours_depuis_derniere_abs"] = (ref - df["date_derniere_absence"]).dt.days
    X["jamais_absent"] = df["date_derniere_absence"].isna().astype(int)
    # v08 : « progression du retrait » (recherche RH) — des absences d'UN jour répétées
    # sur les 3 derniers mois signalent souvent des entretiens d'embauche.
    # Ajoutée EN PLUS des autres absences : la v07, qui les remplaçait, a reculé au public.
    recent = jours.iloc[:, :3]
    X["abs_1j_recentes"] = ((recent > 0) & (recent <= 1)).sum(axis=1)

    # --- Seuils métier (repérés à l'exploration : effets non linéaires) ---
    X["recent_embauche"] = (X["anciennete"] < 0.5).astype(int)      # < 6 mois : peu de départs
    X["perf_faible"] = (df["performance_actuelle"] < 3).astype(int)
    X["sous_paye_et_desengage"] = ((X["ecart_salaire_grade"] < -0.05)
                                   & (df["engagement_actuel"] < 3.3)).astype(int)

    # --- Comparaison aux collègues (v03) ---
    # Calculée à l'intérieur de chaque photo (même date_reference), sans utiliser la cible :
    # un salaire « bas » n'a de sens que comparé à des collègues au même poste.
    by_date = df["date_reference"]
    med_poste = df.groupby([by_date, df["poste"]])["salaire_mensuel"].transform("median")
    med_poste_grade = df.groupby([by_date, df["poste"], df["grade"]])["salaire_mensuel"].transform("median")
    eng_dep = df.groupby([by_date, df["departement"]])["engagement_actuel"].transform("mean")
    X["salaire_vs_poste"] = df["salaire_mensuel"] / med_poste - 1
    X["salaire_vs_poste_grade"] = df["salaire_mensuel"] / med_poste_grade - 1
    X["engagement_vs_dep"] = df["engagement_actuel"] - eng_dep
    X["min_engagement"] = df[["engagement_actuel", "engagement_precedent"]].min(axis=1)
    X["engagement_x_ecart"] = df["engagement_actuel"].fillna(3.5) * X["ecart_salaire_grade"].fillna(0)

    # --- Anomalies de saisie (v04), repérées par cleaning.flag_anomalies ---
    for c in ["anom_salaire_texte", "anom_date", "anom_codes", "anom_libelles"]:
        X[c] = df[c]

    # Volontairement EXCLUES :
    # - taille_departement : moyenne 182 dans le train, 248 dans le test -> dérive
    # - mois de la date de référence : toujours décembre dans le test

    # --- Catégories brutes (encodées dans le Pipeline) ---
    for c in CAT_COLS:
        X[c] = df[c]

    return X
