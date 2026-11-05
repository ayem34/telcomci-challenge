"""Mélange de modèles par les rangs.

La logreg et LightGBM ne produisent pas des probabilités sur la même échelle :
on ne peut pas faire une simple moyenne. On convertit donc chaque score en RANG
(0 = le moins risqué, 1 = le plus risqué), puis on fait la moyenne pondérée des rangs.
Les rangs sont calculés sur le lot prédit, qui correspond toujours à une seule
date de référence (une date de validation, ou le test).
"""
import numpy as np
from scipy.stats import rankdata
from sklearn.base import BaseEstimator, ClassifierMixin, clone


class RankBlend(BaseEstimator, ClassifierMixin):
    def __init__(self, models, weights):
        self.models = models      # liste de Pipelines sklearn
        self.weights = weights    # poids de chaque modèle (somme = 1)

    def fit(self, X, y):
        self.fitted_ = [clone(m).fit(X, y) for m in self.models]
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        ranks = [rankdata(m.predict_proba(X)[:, 1]) / len(X) for m in self.fitted_]
        score = sum(w * r for w, r in zip(self.weights, ranks))
        return np.column_stack([1 - score, score])
