"""Tester une nouvelle piste SANS toucher au code des versions soumises.

Principe : on part des variables d'une version de référence (par défaut la v08),
on AJOUTE la ou les nouvelles variables proposées, et on compare les deux avec
exactement le même protocole (validation sur 3 dates, même part de départs prédits).

Utilisation (dans un notebook, voir notebooks/04_nouvelle_piste.ipynb) :

    from src.essai import comparer

    def ma_piste(df, X):
        # df = données nettoyées (colonnes d'origine), X = variables déjà calculées
        return {"engagement_x_anciennete": X["engagement_actuel"] * X["anciennete"]}

    comparer(ma_piste)

Rien n'est écrit sur le disque : ni soumission, ni journal.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score

from src.features import CAT_COLS
from src.train import load, make_model
from src.validation import VALIDATION_DATES, best_threshold, out_of_fold_scores
from src.versions import VERSIONS, features_for

SEUIL_GAIN = 0.005   # règle de l'équipe : gain moyen minimum pour proposer une nouvelle version


def _evaluer(X, y, dates, C, taux=None):
    """AUC et F1 de chaque date de validation, au même taux de départs prédits."""
    num = [c for c in X.columns if c not in CAT_COLS]
    p = out_of_fold_scores(make_model("logreg", num, CAT_COLS, C=C), X, y, dates)
    seen = ~np.isnan(p)
    if taux is None:
        seuil, _ = best_threshold(y[seen], p[seen])
        taux = float((p[seen] >= seuil).mean())
    f1 = {}
    for d in pd.to_datetime(VALIDATION_DATES):
        m = (dates == d).to_numpy()
        q = p[m]
        f1[str(d.date())] = f1_score(y[m], q >= np.quantile(q, 1 - taux))
    return {"AUC": roc_auc_score(y[seen], p[seen]), **f1, "F1 moyen": np.mean(list(f1.values())), "taux": taux}


def comparer(nouvelle_piste, base: str = "v08"):
    """Compare la version de base avec la version de base + les variables de nouvelle_piste."""
    train, _ = load()
    y, dates = train["target"], train["date_reference"]
    cfg = VERSIONS[base]
    X = features_for(base, train, history=train)
    ajout = pd.DataFrame(nouvelle_piste(train, X), index=X.index)
    deja = [c for c in ajout.columns if c in X.columns]
    if deja:
        raise ValueError(f"Ces variables existent déjà : {deja}. Donne-leur un nouveau nom.")

    ref = _evaluer(X, y, dates, cfg["C"], cfg.get("taux"))
    new = _evaluer(pd.concat([X, ajout], axis=1), y, dates, cfg["C"], ref["taux"])

    table = pd.DataFrame({base: ref, f"{base} + piste": new}).T
    table["taux"] = table["taux"].map(lambda t: f"{t:.1%}")
    print(table.round(4).to_string())

    gain = new["F1 moyen"] - ref["F1 moyen"]
    recent = str(pd.to_datetime(VALIDATION_DATES[-1]).date())
    gain_recent = new[recent] - ref[recent]
    print(f"\nGain moyen : {gain:+.4f} | gain sur la date la plus récente ({recent}) : {gain_recent:+.4f}"
          f" | AUC : {new['AUC'] - ref['AUC']:+.4f}")
    if gain >= SEUIL_GAIN and gain_recent >= 0:
        print("Verdict : piste PROMETTEUSE -> on peut l'intégrer comme nouvelle version (voir le guide, section 14).")
    elif gain > 0:
        print(f"Verdict : gain trop faible (< {SEUIL_GAIN}) ou recul sur la date récente -> probablement du bruit.")
    else:
        print("Verdict : pas de gain -> piste à abandonner (la noter quand même dans les pistes testées).")
    return table


def robustesse(nouvelle_piste, base: str = "v08", Cs=(0.003, 0.005, 0.01)):
    """Deuxième vérification, à faire si comparer() dit « prometteuse ».

    Un vrai signal aide quel que soit le réglage de régularisation C ; un gain dû
    au hasard change de signe dès qu'on bouge C (leçon de l'audit du 5 novembre).
    """
    train, _ = load()
    y, dates = train["target"], train["date_reference"]
    taux = VERSIONS[base].get("taux")
    X = features_for(base, train, history=train)
    X_new = pd.concat([X, pd.DataFrame(nouvelle_piste(train, X), index=X.index)], axis=1)
    gains = {}
    for C in Cs:
        ref = _evaluer(X, y, dates, C, taux)
        gains[f"C = {C}"] = _evaluer(X_new, y, dates, C, ref["taux"])["F1 moyen"] - ref["F1 moyen"]
    table = pd.Series(gains, name="gain de F1").round(4)
    print(table.to_string())
    if all(g > 0 for g in gains.values()):
        print("Verdict : gain positif pour tous les réglages -> piste ROBUSTE, on peut créer la nouvelle version.")
    else:
        print("Verdict : le gain change de signe selon C -> probablement du bruit, ne pas créer de version.")
    return table
