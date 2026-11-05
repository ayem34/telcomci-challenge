"""Écriture ET vérification du fichier de soumission.

Une soumission invalide est rejetée par la plateforme : on la bloque ici,
avant l'envoi, plutôt que de le découvrir après.
"""
import pandas as pd


def check_submission(sub: pd.DataFrame, test_ids: pd.Series) -> None:
    """Lève une erreur si le fichier ne respecte pas le format attendu."""
    assert list(sub.columns) == ["id", "prediction"], "Colonnes : exactement id, prediction"
    assert len(sub) == len(test_ids), f"{len(sub)} lignes au lieu de {len(test_ids)}"
    assert not sub["id"].duplicated().any(), "Identifiants dupliqués"
    assert set(sub["id"]) == set(test_ids), "Identifiants manquants ou inconnus"
    assert sub["prediction"].notna().all(), "Prédictions manquantes"
    assert set(sub["prediction"].unique()) <= {0, 1}, "Prédictions différentes de 0/1"


def write_submission(test_ids: pd.Series, predictions, path: str) -> pd.DataFrame:
    sub = pd.DataFrame({"id": test_ids.to_numpy(), "prediction": predictions.astype(int)})
    check_submission(sub, test_ids)
    sub.to_csv(path, index=False)
    return sub
