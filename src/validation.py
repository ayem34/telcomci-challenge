"""Validation temporelle et choix du seuil.

Le test est la date 2024-12-31 : on prédit le FUTUR. On imite donc cette
situation : on entraîne sur le passé et on valide sur la date suivante.
Pour plus de robustesse, on répète sur 3 dates de validation
(2023-06, 2023-12, 2024-06), chaque fois en n'utilisant que les dates antérieures.
"""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import f1_score

VALIDATION_DATES = ["2023-06-30", "2023-12-31", "2024-06-30"]


def temporal_folds(dates: pd.Series):
    """Renvoie (index_train, index_validation) pour chaque date de validation."""
    for d in pd.to_datetime(VALIDATION_DATES):
        yield np.where(dates < d)[0], np.where(dates == d)[0]


def out_of_fold_scores(model, X, y, dates):
    """Probabilités prédites sur chaque date de validation, par un modèle
    qui n'a vu que les dates précédentes. Lignes non validées = NaN."""
    proba = np.full(len(y), np.nan)
    for tr_idx, va_idx in temporal_folds(dates):
        m = clone(model).fit(X.iloc[tr_idx], y.iloc[tr_idx])
        proba[va_idx] = m.predict_proba(X.iloc[va_idx])[:, 1]
    return proba


def best_threshold(y_true, proba):
    """Seuil qui maximise le F1 (cherché de 0,05 à 0,95)."""
    grid = np.arange(0.05, 0.951, 0.01)
    scores = [f1_score(y_true, proba >= t) for t in grid]
    i = int(np.argmax(scores))
    return float(grid[i]), float(scores[i])


def f1_by_date(y_true, proba, dates, threshold):
    """F1 de chaque date de validation : un score stable = un modèle fiable."""
    out = {}
    for d in pd.to_datetime(VALIDATION_DATES):
        mask = (dates == d).to_numpy()
        out[str(d.date())] = round(f1_score(y_true[mask], proba[mask] >= threshold), 4)
    return out
